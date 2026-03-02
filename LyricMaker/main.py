import whisper
from pydub import AudioSegment
from difflib import SequenceMatcher
import json

def load_real_lyrics(path):
    """실제 가사를 음절 단위로 로드"""
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    syllables = []
    for line in lines:
        line = line.strip()
        if line:
            syllables.extend(list(line))  # 한 글자(음절) 단위로 분리
    return syllables

def align_syllables(whisper_syllables, real_syllables):
    """Whisper 음절과 실제 가사 음절을 간단히 정렬"""
    sm = SequenceMatcher(None, whisper_syllables, real_syllables)
    aligned = []
    for opcode, i1, i2, j1, j2 in sm.get_opcodes():
        if opcode == "equal":
            for w_syl, r_syl in zip(whisper_syllables[i1:i2], real_syllables[j1:j2]):
                aligned.append((w_syl, r_syl))
        elif opcode in ("replace", "insert", "delete"):
            for r_syl in real_syllables[j1:j2]:
                aligned.append(("", r_syl))  # Whisper 음절이 없으면 빈 문자열
    return aligned

def audio_to_lrc_json(audio_path, lyrics_path, output_json):
    model = whisper.load_model("small")

    # 오디오 변환
    audio = AudioSegment.from_file(audio_path)
    audio.export("temp.wav", format="wav")

    # Whisper segment 추출
    result = model.transcribe(
        "temp.wav", 
        language="ko", 
        word_timestamps=True,  # 단어별 시작/종료 시간 추출
    )
    segments = result["segments"]

    all_whisper_syllables = []
    segment_times = []

    # segment -> 음절 단위 균등 분배
    for seg in segments:
        text = seg["text"].strip()
        syllables = list(text)
        duration = seg["end"] - seg["start"]
        if len(syllables) == 0:
            continue
        syl_duration = duration / len(syllables)
        for i, syl in enumerate(syllables):
            start_time = seg["start"] + i * syl_duration
            all_whisper_syllables.append((syl, start_time, syl_duration))
        segment_times.append((seg["start"], seg["end"], len(syllables)))

    # 3. 실제 가사 파일 로드 (문장 단위)
    with open(lyrics_path, "r", encoding="utf-8") as f:
        real_sentences = [line.strip() for line in f if line.strip()]
    # 4. 데이터 매칭 및 구조화
    final_data = []
    
    # Whisper의 세그먼트와 실제 가사 문장을 매칭
    # (일반적으로 노래 한 줄 = Whisper 세그먼트 하나가 대응됨)
    for i, real_text in enumerate(real_sentences):
        if i < len(segments):
            seg = segments[i]
            
            sentence_node = {
                "id": i + 1,
                "startTime": round(seg["start"], 3),
                "endTime": round(seg["end"], 3),
                "sentence": real_text,
                "syllables": []
            }
            
            # 문장 내 음절 시간 계산 (균등 배분)
            syllables = list(real_text.replace(" ", "")) # 공백 제외 글자만
            if syllables:
                duration = seg["end"] - seg["start"]
                syl_duration = duration / len(syllables)
                
                for j, char in enumerate(syllables):
                    sentence_node["syllables"].append({
                        "char": char,
                        "time": round(seg["start"] + (j * syl_duration), 3)
                    })
            
            final_data.append(sentence_node)

    # 5. JSON 저장
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    print(f"게임용 문장 데이터 생성 완료: {output_json}")


if __name__ == "__main__":
    audio_file = "song.mp3"
    lyrics_file = "lyric.txt"
    audio_to_lrc_json(audio_file, lyrics_file, "output_song.json")
