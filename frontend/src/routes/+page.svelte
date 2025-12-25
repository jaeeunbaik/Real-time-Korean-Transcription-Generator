<script lang="ts">
  import { onDestroy } from 'svelte';

  let ws: WebSocket | null = null;
  let mediaRecorder: MediaRecorder | null = null;
  let audioStream: MediaStream | null = null;
  let isRecording = false;
  let transcriptions: string[] = [];
  let currentText = '';
  let errorMessage = '';

  const WS_URL = 'ws://localhost:8000/ws/stt';

  function connectWebSocket() {
    ws = new WebSocket(WS_URL);

    ws.onopen = () => {
      console.log('WebSocket 연결됨');
      errorMessage = '';
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'transcription' && data.text) {
        currentText = data.text;
        transcriptions = [...transcriptions, data.text];
      } else if (data.type === 'error') {
        errorMessage = data.message;
      }
    };

    ws. onerror = (error) => {
      console.error('WebSocket 오류:', error);
      errorMessage = 'WebSocket 연결 오류';
    };

    ws.onclose = () => {
      console.log('WebSocket 연결 해제됨');
    };
  }

  async function startRecording() {
    try {
      audioStream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          channelCount: 1,
          sampleRate: 16000
        } 
      });

      mediaRecorder = new MediaRecorder(audioStream, {
        mimeType: 'audio/webm;codecs=opus'
      });

      mediaRecorder.ondataavailable = async (event) => {
        if (event.data. size > 0 && ws?. readyState === WebSocket. OPEN) {
          const arrayBuffer = await event.data.arrayBuffer();
          ws.send(arrayBuffer);
        }
      };

      connectWebSocket();
      mediaRecorder.start(1000);
      isRecording = true;

      console.log('녹음 시작');
    } catch (error) {
      console.error('마이크 접근 오류:', error);
      errorMessage = '마이크 접근 권한이 필요합니다';
    }
  }

  function stopRecording() {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
      mediaRecorder.stop();
    }
    
    if (audioStream) {
      audioStream. getTracks().forEach(track => track.stop());
    }
    
    if (ws) {
      ws.close();
    }

    isRecording = false;
    currentText = '';
    console.log('녹음 중지');
  }

  function clearTranscriptions() {
    transcriptions = [];
    currentText = '';
  }

  onDestroy(() => {
    stopRecording();
  });
</script>

<svelte:head>
  <title>실시간 한국어 음성인식</title>
</svelte:head>

<main>
  <div class="container">
    <h1>🎤 실시간 한국어 음성인식</h1>
    <p class="subtitle">네이버 CLOVA Speech 기반</p>

    <div class="controls">
      {#if ! isRecording}
        <button on:click={startRecording} class="btn btn-start">
          🎙️ 녹음 시작
        </button>
      {:else}
        <button on:click={stopRecording} class="btn btn-stop">
          ⏹️ 녹음 중지
        </button>
      {/if}

      <button 
        on:click={clearTranscriptions} 
        class="btn btn-clear"
        disabled={transcriptions.length === 0}
      >
        🗑️ 텍스트 초기화
      </button>
    </div>

    {#if isRecording}
      <div class="recording-indicator">
        <span class="pulse">🔴</span> 녹음 중...  말씀해주세요
      </div>
    {/if}

    {#if errorMessage}
      <div class="error">
        ⚠️ {errorMessage}
      </div>
    {/if}

    <div class="current-text">
      <h3>현재 인식 중</h3>
      <p class="text-output">{currentText || (isRecording ? '말씀해주세요.. .' : '녹음 버튼을 눌러 시작하세요')}</p>
    </div>

    {#if transcriptions.length > 0}
      <div class="transcriptions">
        <h3>인식 기록 ({transcriptions.length}개)</h3>
        <ul>
          {#each transcriptions. slice().reverse() as text, i}
            <li>
              <span class="number">{transcriptions.length - i}</span>
              <span class="text">{text}</span>
            </li>
          {/each}
        </ul>
      </div>
    {/if}
  </div>
</main>

<style>
  : global(body) {
    margin: 0;
    padding:  0;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background:  linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    min-height: 100vh;
  }

  .container {
    max-width: 900px;
    margin: 0 auto;
    padding: 2rem;
  }

  h1 {
    text-align: center;
    color: white;
    font-size: 2.5rem;
    margin-bottom: 0.5rem;
  }

  .subtitle {
    text-align: center;
    color:  rgba(255, 255, 255, 0.9);
    font-size: 1.1rem;
    margin-bottom:  2rem;
  }

  .controls {
    display: flex;
    gap: 1rem;
    justify-content:  center;
    margin:  2rem 0;
    flex-wrap: wrap;
  }

  .btn {
    padding: 1rem 2rem;
    font-size: 1.1rem;
    border: none;
    border-radius: 12px;
    cursor: pointer;
    transition: all 0.3s;
    font-weight: 600;
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
  }

  .btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  . btn-start {
    background:  #4CAF50;
    color:  white;
  }

  . btn-start:hover: not(:disabled) {
    background: #45a049;
    transform: translateY(-2px);
  }

  .btn-stop {
    background: #f44336;
    color: white;
  }

  .btn-clear {
    background: #2196F3;
    color:  white;
  }

  . recording-indicator {
    text-align: center;
    font-size: 1.3rem;
    color: white;
    background: rgba(244, 67, 54, 0.2);
    padding: 1rem;
    border-radius: 12px;
    margin:  1rem 0;
  }

  .pulse {
    animation: pulse 1. 5s infinite;
  }

  @keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
  }

  . error {
    background: #ffebee;
    color: #c62828;
    padding:  1rem;
    border-radius: 12px;
    margin: 1rem 0;
    text-align: center;
  }

  .current-text {
    background: white;
    padding: 2rem;
    border-radius:  16px;
    margin: 1. 5rem 0;
    box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
  }

  .current-text h3 {
    margin-top: 0;
    color:  #667eea;
  }

  .text-output {
    font-size: 1.4rem;
    color: #333;
    min-height: 60px;
    margin:  0;
  }

  .transcriptions {
    background: white;
    padding: 2rem;
    border-radius:  16px;
    margin: 1.5rem 0;
    box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
  }

  .transcriptions h3 {
    margin-top:  0;
    color: #667eea;
  }

  .transcriptions ul {
    list-style: none;
    padding: 0;
  }

  .transcriptions li {
    padding: 1rem;
    margin:  0.75rem 0;
    background: #f8f9fa;
    border-radius: 8px;
    display: flex;
    gap: 1rem;
    align-items:  center;
  }

  .number {
    background: #667eea;
    color: white;
    width: 32px;
    height: 32px;
    border-radius:  50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 600;
    flex-shrink: 0;
  }

  .text {
    color: #333;
    font-size: 1.1rem;
  }
</style>