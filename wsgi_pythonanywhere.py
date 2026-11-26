# ==============================================================================
# KONFIGURASI WSGI UNTUK PYTHONANYWHERE.COM
# Salin seluruh isi file ini ke file konfigurasi WSGI di tab "Web" PythonAnywhere
# (biasanya berlokasi di: /var/www/<username>_pythonanywhere_com_wsgi.py)
# ==============================================================================

import sys
import os

# GANTI 'username' DENGAN NAMA PENGGUNA AKUN PYTHONANYWHERE ANDA
USERNAME = "username"

# Jalur direktori proyek RoadGuard di PythonAnywhere
project_home = f"/home/{USERNAME}/RoadGuard"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Impor objek aplikasi Flask dari app.py
from app import app as application
