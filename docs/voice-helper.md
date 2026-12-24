# Voice helper (previews only)

`scripts/voice.py` makes new voices with Qwen3-TTS 1.7B VoiceDesign (free, Apache 2.0, runs on the CPU, about 40 to 50 s per 10 s of audio).
1. Set up once, outside the repo: a venv with `pip install qwen-tts "setuptools<81" soundfile`. Weights (4.3 GB) go to a scratch folder (`HF_HOME`), never into git.
2. One line: `python3 scripts/voice.py --name old --desc "old man in his 70s, deep, warm" --text "Hello." --seed 7`.
3. Lock a voice: the first run saves `voices/<name>.json` (model, description, seed). The same name later always uses that description and seed. Delete the file to design a new voice.
4. Conversation: put `CHARACTER: words` rows in a file, then `--dialogue file.txt [--only 1,6] --join review/voices/preview.mp3 --pause 4=1,18=2`. It loads the model once and adds silence only.
5. Listen to the wav or mp3 in `review/voices/`. The helper never stretches, shifts or filters audio, and never touches avatar or Flow clip audio.
