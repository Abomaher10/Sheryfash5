#!/usr/bin/env bash
# تشغيل البوت مع إعادة تشغيل تلقائي لو وقع
cd "$(dirname "$0")"
export PYTHONUNBUFFERED=1
while true; do
    python3 bot.py
    echo "[!] البوت وقف — هيقوم تاني بعد 5 ثواني"
    sleep 5
done
