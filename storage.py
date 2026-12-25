"""Private image objects. Only names are stored in existing product and delivery columns."""
import os
import re
from io import BytesIO
from uuid import uuid4
from urllib.parse import quote
import requests
from PIL import Image, ImageOps
from flask import Response, abort


def options():
    host = os.getenv('SUPABASE_URL', '').rstrip('/')
    key = (os.getenv('SUPABASE_SECRET_KEY') or os.getenv('SUPABASE_SERVICE_ROLE_KEY', '')).strip()
    bucket = os.getenv('SUPABASE_STORAGE_BUCKET') or 'etabo-images'
    if not key or not re.fullmatch(r'https://[a-z0-9.-]+', host) or not re.fullmatch(r'[A-Za-z0-9_-]+', bucket):
        return None
    headers = {'apikey': key}
    if not key.startswith('sb_secret_'):
        headers['Authorization'] = f'Bearer {key}'
    return f'{host}/storage/v1/object/{bucket}/', headers


def image_bytes(file):
    with Image.open(file.stream, formats=['JPEG', 'PNG', 'WEBP', 'GIF']) as im:
        if im.width * im.height > 20000000:
            raise ValueError('Image dimensions are too large.')
        im.thumbnail((1800, 1800))
        out = BytesIO()
        ImageOps.exif_transpose(im).convert('RGB').save(out, 'JPEG', quality=83)
        return out.getvalue()


def upload(file, folder=''):
    configured = options()
    if not configured:
        abort(503, description="Image storage is unavailable. Contact the market administrator.")
    url, headers = configured
    name = (folder + '/' if folder else '') + uuid4().hex + '.jpg'
    headers['Content-Type'] = 'image/jpeg'
    try:
        response = requests.post(url + name, data=file.etabo_jpeg, headers=headers, timeout=12, allow_redirects=False)
        if response.status_code not in (200, 201):
            abort(502, description='Photo upload failed. Check the private storage bucket.')
    except requests.RequestException:
        abort(502, description='Photo service unavailable. Please try again.')
    return name


def download(name):
    configured = options()
    if not configured or not re.fullmatch(r'(?:delivery_proofs/)?[A-Za-z0-9_-][A-Za-z0-9_.-]*', name):
        abort(404)
    url, headers = configured
    try:
        with requests.get(url + quote(name), headers=headers, timeout=12, stream=True, allow_redirects=False) as r:
            kind = r.headers.get('Content-Type', '').split(';')[0]
            if r.status_code != 200 or kind not in {'image/jpeg','image/png','image/webp','image/gif'}:
                abort(404)
            data = r.raw.read(4000001)
            if len(data) > 4000000:
                abort(413)
            return Response(data, mimetype=kind, headers={'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'})
    except requests.RequestException:
        abort(502)
