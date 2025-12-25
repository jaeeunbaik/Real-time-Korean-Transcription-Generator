# 실시간 한국어 음성인식 (Real-time Korean Transcription Generator)

버튼 클릭으로 실시간 음성인식을 시작하고 텍스트를 출력하는 웹 애플리케이션입니다.

## 🎯 주요 기능

- 🎙️ 버튼 클릭으로 실시간 녹음 시작/중지
- 🗣️ 네이버 CLOVA Speech API를 사용한 한국어 음성인식
- 📝 인식된 텍스트 실시간 출력
- 📋 인식 기록 저장 및 표시
- 🗑️ 텍스트 초기화 기능

## 🛠️ 기술 스택

### 백엔드
- Python 3.8+
- FastAPI
- WebSocket
- aiohttp

### 프론트엔드
- SvelteKit
- TypeScript
- Web Audio API

### API
- 네이버 CLOVA Speech Recognition API

## 📋 사전 요구사항

1. **Python 3.8 이상**
2. **Node.js 18 이상**
3. **네이버 클라우드 플랫폼 계정 및 CLOVA Speech API 키**

### 네이버 API 키 발급 방법

1. [네이버 클라우드 플랫폼](https://www.ncloud.com/) 접속 및 회원가입
2. Console → AI·NAVER API → AI·NAVER API 선택
3. Application 등록
4. CLOVA Speech Recognition (CSR) 서비스 선택
5. Client ID와 Client Secret 발급

## 🚀 설치 및 실행

### 1. 레포지토리 클론

```bash
git clone https://github.com/jaeeunbaik/Real-time-Korean-Transcription-Generator.git
cd Real-time-Korean-Transcription-Generator
```

### 2. 백엔드 설정

```bash
cd backend

# 가상환경 생성 (선택사항)
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 패키지 설치
pip install -r requirements.txt

# 환경 변수 설정
cp .env.example .env
# . env 파일을 열어 네이버 API 키 입력
```

**`.env` 파일 설정:**
```env
NAVER_CLIENT_ID=your_client_id_here
NAVER_CLIENT_SECRET=your_client_secret_here
```

### 3. 백엔드 실행

```bash
python main.py
```

서버가 `http://localhost:8000`에서 실행됩니다.

### 4. 프론트엔드 설정 및 실행

새 터미널을 열고:

```bash
cd frontend

# 패키지 설치
npm install

# 개발 서버 실행
npm run dev
```

브라우저에서 `http://localhost:5173` 접속

## 💡 사용 방법

1. 웹 브라우저에서 애플리케이션 접속
2. **"녹음 시작"** 버튼 클릭
3. 마이크 권한 허용
4. 말하기 시작
5. 실시간으로 텍스트 변환 결과 확인
6. **"녹음 중지"** 버튼으로 종료
7. **"텍스트 초기화"** 버튼으로 기록 삭제

## 📁 프로젝트 구조

```
Real-time-Korean-Transcription-Generator/
├── backend/
│   ├── main.py                 # FastAPI 서버
│   ├── requirements.txt        # Python 의존성
│   ├── . env. example           # 환경 변수 템플릿
│   ├── . gitignore
│   └── README.md
├── frontend/
│   ├── src/
│   │   ├── routes/
│   │   │   └── +page.svelte   # 메인 페이지
│   │   └── app.html
│   ├── package.json
│   ├── svelte.config.js
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── README.md
├── .gitignore
└── README.md
```

## 🔧 트러블슈팅

### 마이크 접근 권한 오류
- HTTPS 환경 또는 localhost에서만 마이크 접근 가능
- 브라우저 설정에서 마이크 권한 확인

### WebSocket 연결 오류
- 백엔드 서버가 실행 중인지 확인
- 방화벽 설정 확인
- 백엔드가 `http://localhost:8000`에서 실행 중인지 확인

### API 오류
- 네이버 API 키가 올바르게 설정되었는지 확인
- `.env` 파일이 `backend/` 디렉토리에 있는지 확인
- API 사용량 제한 확인

### 음성 인식이 안 되는 경우
- 마이크가 제대로 연결되어 있는지 확인
- 브라우저 콘솔에서 에러 메시지 확인
- 네이버 API 키가 유효한지 확인

## 🌐 지원 브라우저

- Chrome/Edge (권장)
- Firefox
- Safari

## 📄 라이선스

MIT License

## 👤 작성자

[jaeeunbaik](https://github.com/jaeeunbaik)

## 🙏 감사의 말

이 프로젝트는 네이버 클라우드 플랫폼의 CLOVA Speech API를 사용합니다. 