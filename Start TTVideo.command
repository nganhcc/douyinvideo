#!/bin/bash

cd -- "$(dirname -- "$0")" || exit 1
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"

url="http://127.0.0.1:${TTVIDEO_WEBUI_PORT:-8787}/"
python=".venv-voice/bin/python"

webui_running() {
    local page
    page="$(curl --fail --silent --max-time 1 "$url")" || return 1
    [[ "$page" == *'id="web_translation_panel"'* ]]
}

if webui_running; then
    exec open "$url"
fi

if [[ ! -x "$python" ]]; then
    echo "Không tìm thấy môi trường Python .venv-voice. Hãy kiểm tra hướng dẫn cài đặt trong README.md."
    exit 1
fi

# Wait for the foreground server before opening the browser.
server_pid=$$
(
    for ((attempt = 0; attempt < 50; attempt++)); do
        kill -0 "$server_pid" 2>/dev/null || exit 0
        if webui_running; then
            open "$url"
            exit
        fi
        sleep 0.1
    done
    echo "Chưa mở được Web UI tự động. Khi server sẵn sàng, mở $url trong trình duyệt."
) &

exec "$python" -u webui.py
