"""Apply pyatv PR #2847 (tvOS 26.5 Companion fix) to the bundled pyatv.

Stopgap until the fix ships in a pyatv release that Home Assistant bundles.
See https://github.com/postlund/pyatv/pull/2847
"""

import importlib.metadata as metadata
import pathlib
import sys

EXPECTED_VERSION = "0.17.0"

version = metadata.version("pyatv")
if version != EXPECTED_VERSION:
    sys.exit(
        f"ERROR: expected pyatv {EXPECTED_VERSION}, image bundles {version}. "
        "Re-check PR #2847 still applies, then update this script."
    )

import pyatv

api_path = pathlib.Path(pyatv.__file__).parent / "protocols/companion/api.py"
source = api_path.read_text()

if "_tv_rc_session_start" in source:
    print("Already patched; nothing to do")
    sys.exit(0)

call_old = "        await self._session_start()\n        await self._text_input_start()"
call_new = (
    "        await self._session_start()\n"
    "        await self._tv_rc_session_start()\n"
    "        await self._text_input_start()"
)
if call_old not in source:
    sys.exit("ERROR: connect() call site not found; patch is stale")
source = source.replace(call_old, call_new, 1)

anchor = "    async def _session_stop(self) -> None:"
if anchor not in source:
    sys.exit("ERROR: _session_stop anchor not found; patch is stale")
new_method = (
    "    async def _tv_rc_session_start(self) -> None:\n"
    '        _LOGGER.debug("TV RC session start")\n'
    "        resp = await self._send_command(\n"
    '            "TVRCSessionStart", {"ProtocolVersionKey": "1.2"}\n'
    "        )\n"
    '        content = resp.get("_c")\n'
    "        if content is None:\n"
    '            raise exceptions.ProtocolError("missing content")\n'
    "\n"
    '        _LOGGER.debug("Started TV RC session with %s", content)\n'
    "\n" + anchor
)
source = source.replace(anchor, new_method, 1)

api_path.write_text(source)
print(f"Patched {api_path} for tvOS 26.5 (pyatv PR #2847)")
