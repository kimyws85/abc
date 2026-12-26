"""드라이브 ai 폴더를 읽어 data.js 를 갱신한다.  사용법: python sync.py

주의: data.js 에는 폴더 안 파일의 이름과 링크, 아래 EMBED 에 적은 파일의 본문이 들어간다.
      깃에 올리기 전에 data.js 내용을 확인할 것. 인증 정보는 저장하지 않는다.
"""
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

FOLDER_ID = "1fbFDWG9DdxQk5EsGw3iWLY8ptsjTR2vY"
EMBED = {"날씨.md"}  # 본문까지 페이지에 싣는 파일
HERE = Path(__file__).parent


def environment():
    env = dict(os.environ)
    if os.name == "nt":  # 새로 열지 않은 터미널에서도 사용자 환경변수를 읽는다
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            for name in ("GOOGLE_WORKSPACE_CLI_CLIENT_ID", "GOOGLE_WORKSPACE_CLI_CLIENT_SECRET",
                         "GOOGLE_WORKSPACE_PROJECT_ID"):
                try:
                    env[name] = winreg.QueryValueEx(key, name)[0]
                except FileNotFoundError:
                    pass
    return env


def command():
    """Windows 의 gws.cmd 는 JSON 따옴표를 깨뜨리므로 node 로 직접 실행한다."""
    gws = shutil.which("gws")
    if not gws:
        sys.exit("gws 를 찾을 수 없습니다. npm install -g @googleworkspace/cli")
    run = Path(gws).parent / "node_modules" / "@googleworkspace" / "cli" / "run.js"
    return ["node", str(run)] if run.exists() else [gws]


def gws(*args, cwd=None):
    result = subprocess.run(command() + list(args), capture_output=True, env=environment(), cwd=cwd)
    if result.returncode:
        sys.exit("gws 오류:\n" + result.stdout.decode("utf-8", "replace"))
    return result.stdout.decode("utf-8")


def main():
    listing = json.loads(gws("drive", "files", "list", "--params", json.dumps({
        "q": f"'{FOLDER_ID}' in parents and trashed=false",
        "fields": "nextPageToken,files(id,name,mimeType,modifiedTime,webViewLink,permissions(type))",
        "orderBy": "name", "pageSize": 100,
    })))
    files = []
    for f in listing.get("files", []):
        item = {
            "id": f["id"], "name": f["name"], "type": f["mimeType"],
            "modified": f["modifiedTime"], "link": f["webViewLink"].split("?")[0],
            "public": any(p.get("type") == "anyone" for p in f.get("permissions", [])),
        }
        if f["name"] in EMBED:
            tmp = HERE / ".download.tmp"
            gws("drive", "files", "get", "--params", json.dumps({"fileId": f["id"], "alt": "media"}),
                "--output", tmp.name, cwd=HERE)
            item["content"] = tmp.read_text(encoding="utf-8")
            tmp.unlink()
        files.append(item)

    data = {
        "folder": f"https://drive.google.com/drive/folders/{FOLDER_ID}",
        "synced": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "files": files,
    }
    (HERE / "data.js").write_text(
        "window.DRIVE_DATA = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")
    print(f"data.js 갱신: 파일 {len(files)}개")


if __name__ == "__main__":
    main()
