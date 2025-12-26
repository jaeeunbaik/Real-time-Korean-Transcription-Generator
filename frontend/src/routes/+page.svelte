<script lang="ts">
  import { onDestroy } from 'svelte';

  let ws: WebSocket | null = null;
  let audioContext: AudioContext | null = null;
  let audioWorkletNode: AudioWorkletNode | null = null;
  let audioStream: MediaStream | null = null;
  let isRecording = false;
  let transcriptions: string[] = [];
  let currentText = '';
  let errorMessage = '';
  let lastPartialText = '';  // 마지막 중간 결과 저장

  const WS_URL = 'ws://localhost:8000/ws/stt';

  function connectWebSocket() {
    ws = new WebSocket(WS_URL);

    ws.onopen = () => {
      console.log('WebSocket 연결됨');
      errorMessage = '';
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      console.log('📩 WebSocket 메시지 받음:', data);
      
      if (data.type === 'transcription' && data.text) {
        // 최종 인식 결과 - 리스트에 추가
        console.log('✅ 최종 텍스트:', data.text);
        currentText = '';  // 현재 텍스트 초기화
        transcriptions = [...transcriptions, data.text];
        console.log('📝 transcriptions 업데이트:', transcriptions);
      } else if (data.type === 'partial' && data.text) {
        // 중간 결과 - 실시간 표시
        console.log('⏳ 중간 텍스트:', data.text);
        currentText = data.text;
        console.log('💬 currentText 업데이트:', currentText);
      } else if (data.type === 'error') {
        errorMessage = data.message;
      } else {
        console.log('⚠️ 알 수 없는 메시지 타입:', data);
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket 오류:', error);
      errorMessage = 'WebSocket 연결 오류';
    };

    ws.onclose = () => {
      console.log('WebSocket 연결 해제됨');
    };
  }

  async function startRecording() {
    try {
      console.log('🎤 마이크 권한 요청 중...');
      
      audioStream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          channelCount: 1,
          sampleRate: 16000
        } 
      });

      console.log('✅ 마이크 접근 허용됨');
      console.log('📊 오디오 스트림:', audioStream.getAudioTracks()[0].getSettings());

      // WebSocket 먼저 연결
      await new Promise((resolve, reject) => {
        connectWebSocket();
        
        const checkConnection = setInterval(() => {
          if (ws?.readyState === WebSocket.OPEN) {
            clearInterval(checkConnection);
            console.log('✅ WebSocket 연결 완료');
            resolve(true);
          }
        }, 100);
        
        setTimeout(() => {
          clearInterval(checkConnection);
          if (ws?.readyState !== WebSocket.OPEN) {
            reject(new Error('WebSocket 연결 타임아웃'));
          }
        }, 5000);
      });

      audioContext = new AudioContext({ sampleRate: 16000 });
      const source = audioContext.createMediaStreamSource(audioStream);
      
      console.log('🔧 AudioWorklet 설정 중...');
      
      await audioContext.audioWorklet.addModule(
        URL.createObjectURL(
          new Blob([`
            class PCMProcessor extends AudioWorkletProcessor {
              constructor() {
                super();
                this.chunkCount = 0;
              }
              
              process(inputs, outputs, parameters) {
                const input = inputs[0];
                if (input.length > 0) {
                  const channelData = input[0];
                  const pcmData = new Int16Array(channelData.length);
                  
                  for (let i = 0; i < channelData.length; i++) {
                    const s = Math.max(-1, Math.min(1, channelData[i]));
                    pcmData[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
                  }
                  
                  this.chunkCount++;
                  if (this.chunkCount % 100 === 0) {
                    console.log('🎵 오디오 처리 중:', this.chunkCount, '청크');
                  }
                  
                  this.port.postMessage(pcmData.buffer);
                }
                return true;
              }
            }
            registerProcessor('pcm-processor', PCMProcessor);
          `], { type: 'application/javascript' })
        )
      );

      audioWorkletNode = new AudioWorkletNode(audioContext, 'pcm-processor');
      
      let sentCount = 0;
      audioWorkletNode.port.onmessage = (event: MessageEvent) => {
        if (ws?.readyState === WebSocket.OPEN) {
          ws.send(event.data);
          sentCount++;
          if (sentCount % 100 === 0) {
            console.log('📤 WebSocket 전송:', sentCount, '청크');
          }
        } else {
          console.warn('⚠️ WebSocket 연결 안됨:', ws?.readyState);
        }
      };

      source.connect(audioWorkletNode);
      audioWorkletNode.connect(audioContext.destination);

      isRecording = true;

      console.log('✅ 녹음 시작 완료');
    } catch (error) {
      console.error('❌ 오류:', error);
      errorMessage = '오류 발생: ' + (error as Error).message;
    }
  }

  function stopRecording() {
    if (audioWorkletNode) {
      audioWorkletNode.disconnect();
      audioWorkletNode = null;
    }
    
    if (audioContext) {
      audioContext.close();
      audioContext = null;
    }
    
    if (audioStream) {
      audioStream.getTracks().forEach(track => track.stop());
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
    <h1>🎤 실시간 한국어 음성인식 및 자막 생성</h1>

    <div class="controls">
      {#if ! isRecording}
        <button on:click={startRecording} class="btn btn-start">
          🎙️ 자막 생성 시작
        </button>
      {:else}
        <button on:click={stopRecording} class="btn btn-stop">
          ⏹️ 자막 생성 중지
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
  :global(body) {
    margin: 0;
    padding: 0;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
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

  .btn-start {
    background: #4CAF50;
    color: white;
  }

  .btn-start:hover:not(:disabled) {
    background: #45a049;
    transform: translateY(-2px);
  }

  .btn-stop {
    background: #f44336;
    color: white;
  }

  .btn-clear {
    background: #2196F3;
    color: white;
  }

  .recording-indicator {
    text-align: center;
    font-size: 1.3rem;
    color: white;
    background: rgba(244, 67, 54, 0.2);
    padding: 1rem;
    border-radius: 12px;
    margin: 1rem 0;
  }

  .pulse {
    animation: pulse 1.5s infinite;
  }

  @keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
  }

  .error {
    background: #ffebee;
    color: #c62828;
    padding: 1rem;
    border-radius: 12px;
    margin: 1rem 0;
    text-align: center;
  }

  .current-text {
    background: white;
    padding: 2rem;
    border-radius: 16px;
    margin: 1.5rem 0;
    box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
  }

  .current-text h3 {
    margin-top: 0;
    color: #667eea;
  }

  .text-output {
    font-size: 1.4rem;
    color: #333;
    min-height: 60px;
    margin: 0;
  }

  .transcriptions {
    background: white;
    padding: 2rem;
    border-radius: 16px;
    margin: 1.5rem 0;
    box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
  }

  .transcriptions h3 {
    margin-top: 0;
    color: #667eea;
  }

  .transcriptions ul {
    list-style: none;
    padding: 0;
  }

  .transcriptions li {
    padding: 1rem;
    margin: 0.75rem 0;
    background: #f8f9fa;
    border-radius: 8px;
    display: flex;
    gap: 1rem;
    align-items: center;
  }

  .number {
    background: #667eea;
    color: white;
    width: 32px;
    height: 32px;
    border-radius: 50%;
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