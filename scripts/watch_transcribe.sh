#!/usr/bin/env bash

set -u

WATCH_DIR="/mnt/d/reels"
WINDOWS_TRANSCRIPTS_DIR="/mnt/d/reels/transcripts"

BASE_DIR="/home/waigisteve/reels"
INCOMING_DIR="$BASE_DIR/incoming"
TRANSCRIPTS_DIR="$BASE_DIR/transcripts"
PROCESSED_DIR="$BASE_DIR/processed"
LOG_DIR="$BASE_DIR/logs"

WHISPER_BIN="$BASE_DIR/whisper-env/bin/whisper"

MODEL="small"
OUTPUT_FORMAT="all"

mkdir -p "$INCOMING_DIR" "$TRANSCRIPTS_DIR" "$PROCESSED_DIR" "$LOG_DIR" "$WINDOWS_TRANSCRIPTS_DIR"

LOG_FILE="$LOG_DIR/transcription-watch.log"

echo "==================================================" >> "$LOG_FILE"
echo "Watcher started at $(date)" >> "$LOG_FILE"
echo "Watching: $WATCH_DIR" >> "$LOG_FILE"
echo "Saving transcripts to: $WINDOWS_TRANSCRIPTS_DIR" >> "$LOG_FILE"
echo "Using Whisper: $WHISPER_BIN" >> "$LOG_FILE"
echo "==================================================" >> "$LOG_FILE"

process_file() {
    local source_file="$1"
    local filename
    filename="$(basename "$source_file")"

    case "$filename" in
        *.crdownload|*.part|*.tmp)
            echo "[$(date)] Skipping temporary file: $filename" >> "$LOG_FILE"
            return
            ;;
    esac

    case "$filename" in
        *"(Input audio)"*)
            echo "[$(date)] Skipping input/microphone audio: $filename" >> "$LOG_FILE"
            return
            ;;
    esac

    case "$filename" in
        *.avi|*.AVI)
            local matching_wav="$WATCH_DIR/$filename (System sounds).wav"
            if [ -f "$matching_wav" ]; then
                echo "[$(date)] Skipping AVI because matching System sounds WAV exists: $filename" >> "$LOG_FILE"
                return
            fi
            ;;
    esac

    local marker_file="$PROCESSED_DIR/$filename.done"
    local working_file="$INCOMING_DIR/$filename"

    if [ -f "$marker_file" ]; then
        echo "[$(date)] Skipping already processed file: $filename" >> "$LOG_FILE"
        return
    fi

    echo "[$(date)] New file detected: $filename" >> "$LOG_FILE"

    sleep 10

    cp "$source_file" "$working_file"

    if [ ! -f "$working_file" ]; then
        echo "[$(date)] ERROR: Failed to copy file: $filename" >> "$LOG_FILE"
        return
    fi

    echo "[$(date)] Starting Whisper transcription: $filename" >> "$LOG_FILE"

    "$WHISPER_BIN" "$working_file" \
        --model "$MODEL" \
        --task transcribe \
        --output_format "$OUTPUT_FORMAT" \
        --output_dir "$TRANSCRIPTS_DIR" >> "$LOG_FILE" 2>&1

    if [ $? -eq 0 ]; then
        echo "[$(date)] Transcription completed: $filename" >> "$LOG_FILE"

        local base_no_ext="${filename%.*}"

        cp "$TRANSCRIPTS_DIR/$base_no_ext".* "$WINDOWS_TRANSCRIPTS_DIR/" 2>> "$LOG_FILE"

        touch "$marker_file"

        echo "[$(date)] Transcript files copied to Windows folder for: $filename" >> "$LOG_FILE"
    else
        echo "[$(date)] ERROR: Transcription failed for: $filename" >> "$LOG_FILE"
    fi
}

while true; do
    find "$WATCH_DIR" -maxdepth 1 -type f \( \
        -iname "*System sounds*.wav" -o \
        -iname "*.mp3" -o \
        -iname "*.m4a" -o \
        -iname "*.mp4" -o \
        -iname "*.mov" -o \
        -iname "*.mkv" -o \
        -iname "*.webm" -o \
        -iname "*.avi" \
    \) | while read -r file; do
        process_file "$file"
    done

    sleep 30
done
