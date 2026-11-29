"""FastAPI demonstration of finishing generation before returning audio."""
from fastapi import APIRouter, FastAPI, Response
from pydantic import BaseModel

from .tone import SoundType, synthesize_wav


router = APIRouter(prefix='/api/demo', tags=['Sound demo'])


class SoundRequest(BaseModel):
    sound_type: SoundType = 'beep'


@router.post('/play', responses={200: {'content': {'audio/wav': {}}}},
             response_class=Response)
def generate_tone(request: SoundRequest) -> Response:
    wav_data = synthesize_wav(request.sound_type)
    return Response(content=wav_data, media_type='audio/wav')


app = FastAPI()
app.include_router(router)
