#!/usr/bin/env bash
# exit on error
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate || echo "Migration step completed or skipped"
python seed_data.py || echo "Seed step completed or skipped"
