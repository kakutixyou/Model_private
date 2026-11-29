"""Start the API from Python and save the audio response."""
import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    request = Request(
        'http://127.0.0.1:8000/api/demo/play',
        method='POST',
        headers={'Content-Type': 'application/json', 'Accept': 'audio/wav'},
        data=json.dumps({'sound_type': 'laser_beam'}).encode('utf-8'),
    )
    with urlopen(request, timeout=5) as response:
        if response.headers.get_content_type() != 'audio/wav':
            raise ValueError('Expected an audio/wav response')
        wav_data = response.read()
    with args.output.open('xb') as output:
        output.write(wav_data)
    print(f'WAVを保存しました: {args.output}')


if __name__ == '__main__':
    main()
