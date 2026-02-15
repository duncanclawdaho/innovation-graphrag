# Voice Mode Guide (Talk to Duncan)

## Fastest way right now (Telegram)
1. Open your chat with Duncan on Telegram.
2. Hold mic and send a voice note.
3. Duncan transcribes and replies in text.

## Get spoken replies too (TTS)
Use one of these in chat:
- `/tts always` → every reply includes audio.
- `/tts inbound` → audio when your message is audio/voice.
- `/tts tagged` → audio only when explicitly tagged.
- `/tts off` → disable audio replies.

## If voice input is not transcribed
- Confirm you sent a **voice note/audio**, not just text.
- Check Gateway has audio transcription configured (`tools.media.audio`).
- Keep clips reasonably short and clear.

## If spoken replies don't play
- Run `/tts always` first.
- Ensure TTS provider is configured in Gateway (`messages.tts`).
- If unavailable, Duncan will still answer in text.

## Privacy note
Voice notes are processed to produce transcripts and responses. Treat voice content like any sensitive message: avoid sharing secrets unless necessary.
