// "드라이브에 넣기" 버튼: 브라우저에서 Google 로그인 후 ai 폴더에 올린다.
// 클라이언트 ID 는 공개되어도 되는 값이다. Secret 은 사용하지 않는다.
// 권한은 drive.file (이 앱이 만들었거나 연 파일만)로 제한한다.
const CLIENT_ID = "357282313040-h7rdfjgtgcifj0bo03tldf68j2rib51q.apps.googleusercontent.com";
const FOLDER_ID = "1fbFDWG9DdxQk5EsGw3iWLY8ptsjTR2vY";
const API = "https://www.googleapis.com";

let token = null, expires = 0, tokenClient = null;
const picker = document.getElementById("picker");
const status = document.getElementById("status");
const say = (message, error = false) => { status.textContent = message; status.className = error ? "error" : ""; };

function signIn() {
  return new Promise((resolve, reject) => {
    if (token && Date.now() < expires) return resolve(token);
    if (!window.google?.accounts) return reject(new Error("Google 로그인 모듈을 불러오지 못했습니다."));
    tokenClient ??= google.accounts.oauth2.initTokenClient({
      client_id: CLIENT_ID, scope: API + "/auth/drive.file", callback: () => {},
    });
    tokenClient.callback = r => {
      if (r.error) return reject(new Error(r.error_description || r.error));
      token = r.access_token;
      expires = Date.now() + (r.expires_in - 60) * 1000;
      resolve(token);
    };
    tokenClient.error_callback = e => reject(new Error(e.message || "로그인 창이 닫혔습니다."));
    tokenClient.requestAccessToken();
  });
}

async function api(url, options = {}) {
  const res = await fetch(url, { ...options, headers: { ...options.headers, Authorization: "Bearer " + token } });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.error?.message || "HTTP " + res.status);
  }
  return res;
}

const FIELDS = "id,name,mimeType,modifiedTime,webViewLink";

async function upload(file) {
  const metadata = { name: file.name, parents: [FOLDER_ID] };
  if (/\.pptx$/i.test(file.name)) {  // PPT 는 Google 슬라이드로 변환
    metadata.name = file.name.replace(/\.pptx$/i, "");
    metadata.mimeType = "application/vnd.google-apps.presentation";
  }
  const start = await api(`${API}/upload/drive/v3/files?uploadType=resumable&fields=${FIELDS}`, {
    method: "POST",
    headers: { "Content-Type": "application/json; charset=UTF-8" },
    body: JSON.stringify(metadata),
  });
  return (await api(start.headers.get("Location"), { method: "PUT", body: file })).json();
}

document.querySelectorAll("[data-upload]").forEach(button => button.addEventListener("click", async () => {
  if (location.protocol === "file:") return say("http://localhost:8765 로 열어야 올릴 수 있습니다.", true);
  // 파일 선택창은 클릭 직후에만 열리므로, 로그인한 상태에서는 바로 연다
  if (token && Date.now() < expires) return picker.click();
  try {
    say("Google 로그인 창에서 권한을 허용해 주세요.");
    await signIn();
    say("로그인했습니다. 버튼을 한 번 더 눌러 파일을 고르세요.");
  } catch (e) {
    say("로그인하지 못했습니다: " + e.message, true);
  }
}));

picker.addEventListener("change", async () => {
  const files = [...picker.files];
  let done = 0;
  try {
    await signIn();
    for (const file of files) {
      say(`올리는 중 (${done + 1}/${files.length}): ${file.name}`);
      const f = await upload(file);
      addFile({ id: f.id, name: f.name, type: f.mimeType, modified: f.modifiedTime,
                link: f.webViewLink.split("?")[0], public: false });
      done++;
    }
    say(`${done}개 파일을 ai 폴더에 비공개로 올렸습니다.`);
  } catch (e) {
    say(`${done}개 올린 뒤 실패: ${e.message}`, true);
  } finally {
    picker.value = "";
  }
});
