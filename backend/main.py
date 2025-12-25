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

def generate_requests_from_stream(audio_generator):
    """오디오 스트림을 gRPC 요청으로 변환"""
    # 초기 설정
    yield nest_pb2.NestRequest(
        type=nest_pb2.RequestType.CONFIG,
        config=nest_pb2.NestConfig(
            config=json.dumps({"transcription": {"language": "ko"}})
        )
    )
    
    # 오디오 데이터 스트리밍
    seq_id = 0
    for chunk in audio_generator:
        yield nest_pb2.NestRequest(
            type=nest_pb2.RequestType.DATA,
            data=nest_pb2.NestData(
                chunk=chunk,
                extra_contents=json.dumps({"seqId": seq_id, "epFlag": False})
            )
        )
        seq_id += 1

@app.websocket("/ws/stt")
async def websocket_stt(websocket: WebSocket):
    await websocket.accept()
    print("클라이언트 연결됨")
    
    audio_queue = asyncio.Queue()
    
    async def audio_generator():
        """WebSocket에서 받은 오디오를 yield"""
        while True:
            try:
                chunk = await asyncio.wait_for(audio_queue.get(), timeout=1.0)
                if chunk is None:  # 종료 신호
                    break
                yield chunk
            except asyncio.TimeoutError:
                continue
    
    async def receive_audio():
        """WebSocket에서 오디오 수신"""
        try:
            while True:
                audio_data = await websocket.receive_bytes()
                await audio_queue.put(audio_data)
        except WebSocketDisconnect:
            await audio_queue.put(None)  # 종료 신호
    
    async def send_transcription():
        """gRPC로 음성인식 결과 수신 및 전송"""
        try:
            # gRPC 채널 설정
            channel = grpc. aio.secure_channel(
                GRPC_SERVER,
                grpc.ssl_channel_credentials()
            )
            stub = nest_pb2_grpc.NestServiceStub(channel)
            metadata = (("authorization", f"Bearer {CLIENT_SECRET}"),)
            
            # 오디오 제너레이터 생성
            def sync_generator():
                """동기 제너레이터"""
                # CONFIG 요청
                yield nest_pb2.NestRequest(
                    type=nest_pb2.RequestType. CONFIG,
                    config=nest_pb2.NestConfig(
                        config=json.dumps({"transcription": {"language":  "ko"}})
                    )
                )
                
                # 오디오 데이터 요청
                seq_id = 0
                while True:
                    try:
                        chunk = asyncio.run_coroutine_threadsafe(
                            asyncio.wait_for(audio_queue.get(), timeout=0.1),
                            asyncio.get_event_loop()
                        ).result()
                        
                        if chunk is None: 
                            break
                            
                        yield nest_pb2.NestRequest(
                            type=nest_pb2.RequestType.DATA,
                            data=nest_pb2.NestData(
                                chunk=chunk,
                                extra_contents=json.dumps({"seqId": seq_id, "epFlag": False})
                            )
                        )
                        seq_id += 1
                    except: 
                        continue
            
            # gRPC 스트리밍 호출
            responses = stub.recognize(sync_generator(), metadata=metadata)
            
            async for response in responses:
                result = json.loads(response.contents)
                if "text" in result:
                    await websocket.send_json({
                        "type": "transcription",
                        "text": result["text"]
                    })
            
            await channel.close()
            
        except grpc.RpcError as e:
            await websocket.send_json({
                "type": "error",
                "message": f"gRPC 오류: {e. details()}"
            })
        except Exception as e:
            await websocket.send_json({
                "type": "error",
                "message": str(e)
            })
    
    # 동시 실행
    try:
        await asyncio.gather(
            receive_audio(),
            send_transcription()
        )
    except Exception as e:
        print(f"오류:  {e}")
    finally:
        print("연결 종료")

@app.get("/")
async def root():
    return {"message": "실시간 STT 서버 (gRPC) 실행 중", "status": "ok"}

if __name__ == "__main__": 
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)