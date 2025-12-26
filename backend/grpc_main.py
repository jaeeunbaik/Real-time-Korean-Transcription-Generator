import grpc
import json

import nest_pb2
import nest_pb2_grpc

channel = grpc.secure_channel(
        'clovaspeech-gw.ncloud.com:50051',
        grpc.ssl_channel_credentials()
)
client = NestServiceStub(channel)
metadata = (("authorization", f"Bearer {secretKey}"),) #소문자 authorization 필수 / secretkey는 장문인식 도메인에서 확인
call = client.YourMethod(YourRequest(), metadata=metadata)
