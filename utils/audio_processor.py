import yt_dlp
from pydub import AudioSegment
import os
import shutil
import sys

DOWNLOAD_DIR ="downloads"
os.makedirs(DOWNLOAD_DIR,exist_ok=True)


def _find_deno() -> str | None:
    # yt-dlp needs a JS runtime for YouTube. The pip "deno" package puts the
    # binary next to the Python interpreter, which isn't always on PATH
    # (e.g. on Streamlit Community Cloud).
    try:
        import deno
        return deno.find_deno_bin()
    except Exception:
        pass
    found = shutil.which("deno")
    if found:
        return found
    candidate = os.path.join(os.path.dirname(sys.executable), "deno")
    return candidate if os.path.exists(candidate) else None


def download_youtube_audio(url:str)->str:
    output_path = os.path.join(DOWNLOAD_DIR,"%(title)s.%(ext)s")
    ydl_opts = {
        "format":"bestaudio/best",
        "outtmpl":output_path,
        "noplaylist":True,
        "postprocessors":[
            {
                "key":"FFmpegExtractAudio",
                "preferredcodec":"wav",
                "preferredquality":"192",
            }
        ],
        "quiet":False,
    }
    deno_path = _find_deno()
    if deno_path:
        ydl_opts["js_runtimes"] = {"deno": {"path": deno_path}}

    # with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    #     info = ydl.extract_info(url,download=True)
    #     filename = ydl.prepare_filename(info).replace(".webm",".wav").replace(".m4a",".wav")
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        # After postprocessing, ext is guaranteed to be wav
        base, _ = os.path.splitext(ydl.prepare_filename(info))
        filename = base + ".wav"
    return filename




def save_upload(filename: str, data: bytes) -> str:
    """Write an uploaded file into DOWNLOAD_DIR and return its path."""
    safe_name = os.path.basename(filename) or "upload"
    path = os.path.join(DOWNLOAD_DIR, safe_name)
    with open(path, "wb") as f:
        f.write(data)
    return path


def convert_to_wav(input_path:str) -> str:
    """convert any audio/video file to wav format using pydub"""
    output_path = os.path.splitext(input_path)[0] + "_converted.wav"
    audio = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(output_path,format="wav")
    return output_path




def chunk_audio(wav_path:str,chunk_minutes:int)->list:
    audio = AudioSegment.from_wav(wav_path)
    chunk_ms = chunk_minutes*60*1000

    chunks=[]

    for i, start in enumerate(range(0,len(audio),chunk_ms)):
        chunk = audio[start:start+chunk_ms]
        chunk_path = f"{wav_path}_chunk_{i}.wav"
        chunk.export(chunk_path,format="wav")
        chunks.append(chunk_path)
    return chunks


def process_input(source:str) -> list:
    if source.startswith("https://"):
        wav_path = download_youtube_audio(source)
    else:
        wav_path = convert_to_wav(source)
    
    print("chunking audio....")
    chunks = chunk_audio(wav_path, chunk_minutes=10)
    print(f"Audio ready - {len(chunks)} chunks created.")
    return chunks
