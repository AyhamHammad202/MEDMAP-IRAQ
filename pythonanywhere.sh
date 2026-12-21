#!/bin/bash
set -eu
cd "$(dirname "$0")/Scripts"
exec python -m streamlit run app.py --server.address="unix://${DOMAIN_SOCKET:?}" --server.headless=true --server.enableWebsocketCompression=false --browser.gatherUsageStats=false
