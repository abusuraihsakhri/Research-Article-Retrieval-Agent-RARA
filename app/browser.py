from pathlib import Path
import os
from typing import Optional
from .config import BROWSER_PROFILE_DIR, BROWSER_EXECUTABLE_PATH

class BrowserSession:
    """One persistent authenticated browser context reused across a batch."""

    def __init__(self):
        self.playwright = None
        self.context = None

    async def start(self, headless: bool = False):
        from playwright.async_api import async_playwright
        self.playwright = await async_playwright().start()
        options = {
            "user_data_dir": str(BROWSER_PROFILE_DIR),
            "headless": headless,
            "accept_downloads": True,
        }
        executable = BROWSER_EXECUTABLE_PATH
        if not executable:
            candidates = [
                os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
                os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
                os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
                os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
            ]
            executable = next((p for p in candidates if Path(p).exists()), "")
        if executable:
            options["executable_path"] = executable
        self.context = await self.playwright.chromium.launch_persistent_context(**options)
        return self

    async def new_page(self):
        if self.context is None:
            await self.start(headless=False)
        return await self.context.new_page()

    async def close(self):
        if self.context is not None:
            try:
                await self.context.close()
            finally:
                self.context = None
        if self.playwright is not None:
            try:
                await self.playwright.stop()
            finally:
                self.playwright = None
