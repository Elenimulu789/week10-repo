"""Run repeatable process-level QA. Add --browser for Chromium coverage."""
import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def free_ports(count):
    with ExitStack() as stack:
        sockets = [stack.enter_context(socket.socket()) for _ in range(count)]
        for listener in sockets:
            listener.bind(("127.0.0.1", 0))
        return [listener.getsockname()[1] for listener in sockets]


def get(base, path):
    try:
        response = urlopen(base + path, timeout=3)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.headers, json.load(response)


def ready(base, process):
    for _ in range(80):
        if process.poll() is not None:
            raise RuntimeError(f"Process exited with {process.returncode}")
        try:
            if get(base, "/healthz")[0] == 200:
                return
        except URLError:
            time.sleep(0.05)
    raise RuntimeError(f"Service never became ready at {base}")


def launch(stack, script, env, port, *args):
    url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        [sys.executable, script, *args],
        cwd=ROOT,
        env={**env, "PORT": str(port)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    stack.callback(stop, process)
    ready(url, process)
    return process, url


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def cutover(mode, env):
    subprocess.run([sys.executable, "cutover.py", mode], cwd=ROOT, env=env, check=True)


def browser_qa(base, legacy):
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width, height in [(1920, 1080), (390, 844), (320, 700)]:
            page = browser.new_page(viewport={"width": width, "height": height})
            errors, api = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("requestfailed", lambda request: errors.append(request.url))
            page.on("response", lambda response: api.append((response.url, response.status)) if "/api/" in response.url else None)
            page.goto(base)
            page.get_by_role("button", name="Run all probes").click()
            expect(page.get_by_text("200 · Modern microservice", exact=True)).to_be_visible()
            legacy_status = "200 · Legacy monolith" if legacy.poll() is None else "502 · Gateway"
            expect(page.get_by_text(legacy_status, exact=True)).to_have_count(2)
            assert len(api) == 3 and all(url.startswith(base + "/api/") for url, _ in api), api
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            assert not errors, errors
            print(f"PASS Chromium {width}x{height}: same origin, fits viewport, no uncaught exceptions")
            stop(legacy)
            api.clear()
            page.get_by_role("button", name="Run all probes").click()
            expect(page.get_by_text("502 · Gateway", exact=True)).to_have_count(2)
            expect(page.get_by_text("200 · Modern microservice", exact=True)).to_be_visible()
            expect(page.get_by_role("button", name="Run all probes")).to_be_enabled()
            assert sorted(status for _, status in api) == [200, 502, 502], api
            assert not errors, errors
            page.close()


def main(use_browser):
    with tempfile.TemporaryDirectory() as scratch, ExitStack() as stack:
        legacy_port, modern_port, gateway_port = free_ports(3)
        env = {**os.environ, "ROUTE_FILE": str(Path(scratch) / "policy")}
        legacy, legacy_url = launch(stack, "service.py", env, legacy_port, "legacy")
        _, modern_url = launch(stack, "service.py", env, modern_port, "modern")
        env.update(LEGACY_URL=legacy_url, MODERN_URL=modern_url)
        gateway, base = launch(stack, "gateway.py", env, gateway_port)

        for path in ["/api/users", "/api/orders", "/api/inventory"]:
            status, headers, payload = get(base, path)
            assert status == 200 and headers["X-Served-By"] == "legacy", path
            assert payload["schema"] == "legacy-v1"
        baseline = get(base, "/api/inventory")[2]["items"]
        print("PASS phase 1: all paths served by legacy through one gateway")

        for mode in ["modern", "legacy", "modern"]:
            command = subprocess.Popen([sys.executable, "cutover.py", mode], cwd=ROOT, env=env)
            with command:
                while command.poll() is None:
                    status, headers, payload = get(base, "/api/inventory")
                    assert status == 200 and headers["X-Served-By"] in {"legacy", "modern"}
                    assert payload["items"] == baseline
                assert command.returncode == 0
            status, headers, payload = get(base, "/api/inventory")
            assert status == 200 and headers["X-Served-By"] == mode
            assert payload["items"] == baseline
            assert gateway.poll() is None
        assert get(base, "/api/orders")[1]["X-Served-By"] == "legacy"
        assert get(base, "/api/inventory")[2]["schema"] == "inventory-v2"
        assert get(base, "/api/unknown")[0] == 404
        print("PASS live cutover and rollback: same URL and inventory contract, no failed requests observed")

        if use_browser:
            browser_qa(base, legacy)
        stop(legacy)
        started = time.monotonic()
        status, _, payload = get(base, "/api/users")
        assert status == 502 and payload["upstream"] == "legacy"
        assert time.monotonic() - started < 2
        assert get(base, "/api/orders")[0] == 502
        for _ in range(10):
            status, headers, payload = get(base, "/api/inventory")
            assert status == 200 and headers["X-Served-By"] == "modern"
            assert payload["items"] == baseline
        print("PASS fault isolation: legacy 502, modern inventory 200 on all ten requests")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", action="store_true")
    main(parser.parse_args().browser)
