# Home Assistant + pyatv tvOS 26.5 fix (postlund/pyatv PR #2847).
# HA_VERSION is supplied by the CI workflow; pin it to the HA release you run.
# The patch script verifies the bundled pyatv is 0.17.0 and fails the build
# if it differs.
ARG HA_VERSION=stable
FROM ghcr.io/home-assistant/home-assistant:${HA_VERSION}

COPY patch_pyatv.py /tmp/patch_pyatv.py
RUN python3 /tmp/patch_pyatv.py && rm /tmp/patch_pyatv.py
