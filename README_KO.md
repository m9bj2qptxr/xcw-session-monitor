# XCW Session Monitor

독립형 세션/호스트 모니터링 데모입니다. VALORANT, Riot, Vanguard에 연결하지 않습니다.

## 포함 기능
- 20개 논리 노드
- 데모 세션 360초(6분) 만료
- 대시보드 3초 자동 갱신
- 호스트 CPU/RAM/네트워크 표시
- `/health`, `/api/status`, `/api/sessions`
- `POST /api/demo-session` 으로 데모 세션 생성

## 로컬 실행
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
브라우저에서 `http://127.0.0.1:8000` 접속.

## Railway 공개 배포
1. 이 ZIP을 풀고 GitHub 저장소에 파일을 올립니다.
2. Railway에서 GitHub 저장소로 새 프로젝트를 배포합니다.
3. 서비스 Settings → Networking → Public Networking → Generate Domain을 누릅니다.
4. 발급된 `*.up.railway.app` 주소로 대시보드를 엽니다.

공개 도메인은 Railway가 실제 배포 후 생성합니다. ZIP만으로 인터넷 주소를 미리 만들 수는 없습니다.
