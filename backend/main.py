from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import grpc
import json
import asyncio
import os
from dotenv import load_dotenv
import nest_pb2
import nest_pb2_grpc

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET")
GRPC_SERVER = "clovaspeech-gw.ncloud.com:50051"

# 클로바 음성인식 설정
CLOVA_CONFIG = {
    "transcription": {
        "language": "ko"
    },
    "semanticEpd": {
        "skipEmptyText": False,
        "useWordEpd": True,
        "usePeriodEpd": True,
        "gapThreshold": 500,
        "durationThreshold": 20000,
        "syllableThreshold": 0
    },
    "keywordBoosting": {
        "boostings": [
            {
                "words": "test,test1,test2",
                "weight": 1
            },
            {
                "words": "테스트,테스트1,테스트2",
                "weight": 0.5
            }
        ]
    },
    "forbidden": {
        "forbiddens": "금칙어1,금칙어2"
    }
}

@app.websocket("/ws/stt")
async def websocket_stt(websocket: WebSocket):
    await websocket.accept()
    print("클라이언트 연결됨")
    
    audio_queue = asyncio.Queue()
    is_running = True
    
    async def receive_audio():
        """WebSocket에서 오디오 수신"""
        nonlocal is_running
        try:
            print("📥 오디오 수신 시작")
            chunk_count = 0
            while is_running:
                audio_data = await websocket.receive_bytes()
                chunk_count += 1
                if chunk_count % 100 == 0:
                    print(f"📦 수신한 오디오 청크: {chunk_count}, 크기: {len(audio_data)} bytes")
                await audio_queue.put(audio_data)
        except WebSocketDisconnect:
            print("🔌 WebSocket 연결 해제됨")
            is_running = False
            await audio_queue.put(None)  # 종료 신호
        except Exception as e:
            print(f"❌ 오디오 수신 오류: {e}")
            is_running = False
            await audio_queue.put(None)
    
    async def send_transcription():
        """gRPC로 음성인식 결과 수신 및 전송"""
        nonlocal is_running
        try:
            print("🔗 gRPC 채널 설정 중...")
            # gRPC 채널 설정
            channel = grpc.aio.secure_channel(
                GRPC_SERVER,
                grpc.ssl_channel_credentials()
            )
            stub = nest_pb2_grpc.NestServiceStub(channel)
            metadata = (("authorization", f"Bearer {CLIENT_SECRET}"),)
            
            print("✅ gRPC 채널 연결 완료")
            
            # 오디오 스트림 생성기
            async def audio_stream_generator():
                """오디오 스트림을 gRPC 요청으로 변환"""
                # 초기 설정 요청
                print("⚙️ 클로바 설정 전송 중...")
                yield nest_pb2.NestRequest(
                    type=nest_pb2.RequestType.CONFIG,
                    config=nest_pb2.NestConfig(
                        config=json.dumps(CLOVA_CONFIG)
                    )
                )
                print("✅ 클로바 설정 전송 완료")
                
                # 오디오 데이터 스트리밍
                seq_id = 0
                while is_running:
                    try: 
                        chunk = await asyncio.wait_for(audio_queue.get(), timeout=0.1)
                        
                        if chunk is None:  # 종료 신호
                            print(f"🏁 마지막 오디오 청크 전송 (seqId: {seq_id})")
                            # 마지막 요청 (epFlag: True)
                            yield nest_pb2.NestRequest(
                                type=nest_pb2.RequestType.DATA,
                                data=nest_pb2.NestData(
                                    chunk=b'',
                                    extra_contents=json.dumps({"seqId": seq_id, "epFlag": True})
                                )
                            )
                            break
                        
                        # 오디오 데이터 전송
                        if seq_id % 100 == 0:
                            print(f"🎤 gRPC 전송 중: seqId={seq_id}, 크기={len(chunk)} bytes")
                        yield nest_pb2.NestRequest(
                            type=nest_pb2.RequestType.DATA,
                            data=nest_pb2.NestData(
                                chunk=chunk,
                                extra_contents=json.dumps({"seqId": seq_id, "epFlag": False})
                            )
                        )
                        seq_id += 1
                        
                    except asyncio.TimeoutError:
                        continue
                    except Exception as e: 
                        print(f"스트림 생성 오류: {e}")
                        break
            
            # gRPC 스트리밍 호출
            print("🎧 클로바 응답 대기 중...")
            responses = stub.recognize(audio_stream_generator(), metadata=metadata)
            
            response_count = 0
            async for response in responses:
                try:
                    response_count += 1
                    result = json.loads(response.contents)
                    
                    # 전체 응답 로그
                    print(f"\n{'='*80}")
                    print(f"📨 응답 #{response_count}")
                    print(f"{'='*80}")
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                    print(f"{'='*80}\n")
                    
                    # 클로바 응답 구조: {"transcription": {"text": "...", "epFlag": true/false, ...}}
                    if "transcription" in result:
                        transcription = result["transcription"]
                        
                        if "text" in transcription and transcription["text"]:
                            text = transcription["text"]
                            ep_flag = transcription.get("epFlag", False)
                            epdType = transcription.get("epdType", "unknown")
                            
                            if ep_flag:
                                # EPD 감지 - 최종 결과
                                print(f"✅ 최종 텍스트 (EPD: {epdType}): {text}")
                                await websocket.send_json({
                                    "type": "transcription",
                                    "text": text
                                })
                            else:
                                # 중간 결과 - 실시간 표시
                                print(f"⏳ 중간 결과 (EPD: {epdType}): {text}")
                                await websocket.send_json({
                                    "type": "partial",
                                    "text": text
                                })
                        else:
                            print(f"⚠️ 텍스트 없음")
                    
                    # 설정 성공 응답
                    elif "config" in result:
                        print(f"⚙️ 설정 확인: {result['config'].get('status', 'Unknown')}")
                        
                except json.JSONDecodeError as e:
                    print(f"❌ JSON 파싱 오류: {e}, 원본: {response.contents}")
                except Exception as e:
                    print(f"❌ 응답 처리 오류: {e}")
                    import traceback
                    traceback.print_exc()
            
            print(f"\n🏁 총 {response_count}개의 응답 받음\n")
            await channel.close()
            
        except grpc.RpcError as e:
            error_msg = f"gRPC 오류: {e.code()} - {e.details()}"
            print(error_msg)
            try:
                await websocket.send_json({
                    "type": "error",
                    "message":  error_msg
                })
            except:
                pass
        except Exception as e:
            error_msg = f"예외 발생: {str(e)}"
            print(error_msg)
            try:
                await websocket.send_json({
                    "type":  "error",
                    "message": error_msg
                })
            except:
                pass
        finally:
            is_running = False
    
    # 동시 실행
    try:
        await asyncio.gather(
            receive_audio(),
            send_transcription()
        )
    except Exception as e:
        print(f"WebSocket 오류: {e}")
    finally:
        print("연결 종료")

@app.get("/")
async def root():
    return {"message":  "실시간 STT 서버 (gRPC) 실행 중", "status": "ok"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)