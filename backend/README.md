# 백엔드 서버

FastAPI 기반 WebSocket 서버로 네이버 CLOVA Speech API와 연동됩니다. 

## 설치

```bash
pip install -r requirements.txt
```

## 환경 변수 설정

1. `.env. example`을 `.env`로 복사
2. 네이버 클라우드 플랫폼에서 발급받은 API 키 입력

```
NAVER_CLIENT_ID=your_client_id
NAVER_CLIENT_SECRET=your_client_secret
```

## 실행

```bash
python main.py
```

서버는 `http://localhost:8000`에서 실행됩니다. 