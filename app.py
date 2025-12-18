from flask import (
   Flask, request, redirect, url_for,
   session, flash, render_template_string
)
from functools import wraps
from werkzeug.utils import secure_filename
from datetime import datetime, date, timedelta
import os

from db import get_db

app = Flask(__name__)
app.secret_key = "rahasia-ganti-sendiri"

UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# =====================================================================
# BASE TEMPLATE HTML
# =====================================================================
BASE_HTML = """
<!doctype html>
<html lang="id">
<head>
 <meta charset="utf-8">
 <title>{{ title or "Pelaporan Security" }}</title>
 <meta name="viewport" content="width=device-width, initial-scale=1">

 <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">

 <style>
   body { background: #f5f7fb; }
   .navbar-brand { font-weight: 600; letter-spacing: .03em; }
   .card { border-radius: .8rem; border: none; box-shadow: 0 8px 16px rgba(15,23,42,.06); }
   .btn-rounded { border-radius: 999px; }
   .badge-pill { border-radius: 999px; padding: .35rem .75rem; }

   .sidebar {
     min-height: calc(100vh - 56px);
     border-right: 1px solid #e2e8f0;
     background: #ffffff;
     padding-top: 1rem;
   }
   .sidebar .nav-link { color: #4b5563; font-size: .95rem; margin-bottom: .25rem; }
   .sidebar .nav-link.active,
   .sidebar .nav-link:hover { background: #0d6efd1a; color: #0d6efd; }
 </style>
</head>
<body>

<nav class="navbar navbar-expand-lg navbar-dark bg-dark">
 <div class="container-fluid">
   <a class="navbar-brand" href="{{ url_for('index') }}">Pelaporan Security</a>

   <button class="navbar-toggler" type="button" data-bs-toggle="offcanvas" data-bs-target="#offcanvasSidebar">
     <span class="navbar-toggler-icon"></span>
   </button>

   <div class="d-none d-lg-flex ms-auto align-items-center me-3">
     {% if session.get('user_id') %}
       <span class="text-light small me-3">{{ session.get('username') }} ({{ session.get('role') }})</span>
       <a href="{{ url_for('logout') }}" class="btn btn-outline-light btn-sm btn-rounded">Logout</a>
     {% else %}
       <a href="{{ url_for('login') }}" class="btn btn-outline-light btn-sm btn-rounded">Login</a>
     {% endif %}
   </div>
 </div>
</nav>

<!-- Offcanvas -->
<div class="offcanvas offcanvas-start" id="offcanvasSidebar">
 <div class="offcanvas-header">
   <h5 class="offcanvas-title">Menu</h5>
   <button class="btn-close" data-bs-dismiss="offcanvas"></button>
 </div>
 <div class="offcanvas-body">
   {% if session.get('user_id') %}
     <ul class="nav flex-column">
       {% if session.get('role') == 'security' %}
         <li class="nav-item"><a class="nav-link" href="{{ url_for('list_laporan_saya') }}">Laporan Saya</a></li>
         <li class="nav-item"><a class="nav-link" href="{{ url_for('tambah_laporan') }}">Tambah Laporan</a></li>
       {% elif session.get('role') == 'supervisor' %}
         <li class="nav-item"><a class="nav-link" href="{{ url_for('dashboard') }}">Dashboard</a></li>
         <li class="nav-item"><a class="nav-link" href="{{ url_for('list_laporan_supervisor') }}">Semua Laporan</a></li>
       {% endif %}
       <li class="nav-item mt-3"><a class="nav-link" href="{{ url_for('logout') }}">Logout</a></li>
     </ul>
   {% else %}
     <a class="btn btn-primary w-100 btn-rounded" href="{{ url_for('login') }}">Login</a>
   {% endif %}
 </div>
</div>

<div class="container-fluid">
 <div class="row">

   <!-- Sidebar -->
   <nav class="col-lg-2 d-none d-lg-block sidebar">
     <div class="px-3">

       {% if session.get('user_id') %}
         <div class="small text-muted">Login sebagai</div>
         <div class="fw-semibold">{{ session.get('username') }}</div>
         <div class="text-muted small">{{ session.get('role') }}</div>
         <hr>

         <ul class="nav flex-column">
           {% if session.get('role') == 'security' %}
             <li><a class="nav-link {% if request.endpoint=='list_laporan_saya' %}active{% endif %}" href="{{ url_for('list_laporan_saya') }}">📄 Laporan Saya</a></li>
             <li><a class="nav-link {% if request.endpoint=='tambah_laporan' %}active{% endif %}" href="{{ url_for('tambah_laporan') }}">➕ Tambah Laporan</a></li>
           {% elif session.get('role') == 'supervisor' %}
             <li><a class="nav-link {% if request.endpoint=='dashboard' %}active{% endif %}" href="{{ url_for('dashboard') }}">📊 Dashboard</a></li>
             <li><a class="nav-link {% if request.endpoint in ['list_laporan_supervisor','detail_laporan'] %}active{% endif %}" href="{{ url_for('list_laporan_supervisor') }}">📁 Semua Laporan</a></li>
           {% endif %}
           <li class="mt-3"><a class="nav-link" href="{{ url_for('logout') }}">🚪 Logout</a></li>
         </ul>

       {% else %}
         <p class="text-muted small">Silakan login untuk mengakses menu.</p>
         <a class="btn btn-primary btn-sm btn-rounded" href="{{ url_for('login') }}">Login</a>
       {% endif %}
     </div>
   </nav>

   <!-- MAIN CONTENT -->
   <main class="col-lg-10 ms-auto mt-4">
     <div class="container">

       {% with messages = get_flashed_messages(with_categories=true) %}
         {% for cat, msg in messages %}
           <div class="alert alert-{{ cat }} alert-dismissible fade show">
             {{ msg }}
             <button class="btn-close" data-bs-dismiss="alert"></button>
           </div>
         {% endfor %}
       {% endwith %}

       {{ content|safe }}
     </div>
   </main>

 </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""


# =====================================================================
# FIX: RENDER INNER TEMPLATE + BASE TEMPLATE
# =====================================================================
def render_page(title, inner_html, **context):
   # Render inner HTML terlebih dahulu agar {{ var }} dan {% for %} berjalan
   rendered_inner = render_template_string(inner_html, **context)

   # Baru inject ke base template
   return render_template_string(
       BASE_HTML,
       title=title,
       content=rendered_inner,
       **context
   )


# =====================================================================
# AUTH HELPERS
# =====================================================================
def login_required(f):
   @wraps(f)
   def wrapped(*a, **kw):
       if "user_id" not in session:
           return redirect(url_for("login"))
       return f(*a, **kw)
   return wrapped


def role_required(role):
   def decorator(f):
       @wraps(f)
       def wrapped(*a, **kw):
           if "user_id" not in session:
               return redirect(url_for("login"))
           if session.get("role") != role:
               flash("Anda tidak memiliki akses.", "danger")
               if session.get("role") == "security":
                   return redirect(url_for("list_laporan_saya"))
               return redirect(url_for("dashboard"))
           return f(*a, **kw)
       return wrapped
   return decorator


# =====================================================================
# INDEX
# =====================================================================
@app.route("/")
def index():
   if session.get("user_id"):
       return redirect(url_for("list_laporan_saya") if session.get("role") == "security" else url_for("dashboard"))

   inner = """
   <div class="row justify-content-center">
     <div class="col-lg-7">
       <div class="card p-4">
         <h1 class="fw-bold mb-3">Aplikasi Pelaporan Security</h1>
         <p class="text-muted">
           Sistem untuk mencatat kegiatan security PeTIK II Jombang.
         </p>
         <a href="{{ url_for('login') }}" class="btn btn-primary btn-rounded btn-lg">Masuk</a>
       </div>
     </div>
   </div>
   """

   return render_page("Beranda", inner)


# =====================================================================
# LOGIN
# =====================================================================
@app.route("/login", methods=["GET", "POST"])
def login():
   if request.method == "POST":
       u = request.form["username"].strip()
       p = request.form["password"].strip()

       conn = get_db()
       cur = conn.cursor()

       cur.execute("SELECT * FROM users WHERE username=%s AND password=%s", (u, p))
       user = cur.fetchone()
       conn.close()

       if user:
           session["user_id"] = user["id"]
           session["username"] = user["username"]
           session["role"] = user["role"]

           flash("Login berhasil.", "success")
           return redirect(url_for("list_laporan_saya") if user["role"] == "security" else url_for("dashboard"))

       flash("Username atau password salah.", "danger")

   inner = """
   <div class="row justify-content-center">
     <div class="col-md-5">
       <div class="card p-4">
         <h2 class="text-center mb-3">Login</h2>

         <form method="post">
           <div class="mb-3"><label>Username</label><input class="form-control" name="username" required autofocus></div>
           <div class="mb-3"><label>Password</label><input type="password" class="form-control" name="password" required></div>
           <button class="btn btn-primary btn-rounded w-100">Masuk</button>
         </form>

       </div>
     </div>
   </div>
   """

   return render_page("Login", inner)


@app.route("/logout")
def logout():
   session.clear()
   flash("Anda telah logout.", "info")
   return redirect(url_for("login"))


# =====================================================================
# LAPORAN SECURITY: LIST
# =====================================================================
@app.route("/laporan/saya")
@login_required
@role_required("security")
def list_laporan_saya():
   conn = get_db()
   cur = conn.cursor()

   cur.execute("""
       SELECT l.*, u.username AS nama_security
       FROM laporan l
       JOIN users u ON u.id = l.security_id
       WHERE l.security_id = %s
       ORDER BY l.created_at DESC
   """, (session["user_id"],))
   laporan = cur.fetchall()
   conn.close()

   inner = """
   <div class="page-header d-flex justify-content-between">
     <h2>Laporan Saya</h2>
     <a href="{{ url_for('tambah_laporan') }}" class="btn btn-primary btn-rounded">+ Buat Laporan</a>
   </div>

   <div class="card"><div class="card-body table-responsive">
     <table class="table table-hover">
       <thead>
         <tr>
           <th>ID</th><th>Tanggal</th><th>Judul</th>
           <th>Tingkat</th><th>Status</th><th>Dibuat</th><th>Aksi</th>
         </tr>
       </thead>
       <tbody>
       {% for row in laporan %}
         <tr>
           <td>#{{ row.id }}</td>
           <td>{{ row.tanggal }}</td>
           <td>{{ row.judul }}</td>
           <td>
             {% if row.tingkat_perhatian=='merah' %}
               <span class="badge bg-danger badge-pill">Merah</span>
             {% elif row.tingkat_perhatian=='kuning' %}
               <span class="badge bg-warning text-dark badge-pill">Kuning</span>
             {% else %}
               <span class="badge bg-success badge-pill">Hijau</span>
             {% endif %}
           </td>
           <td>
             {% if row.status_dibaca %}
               <span class="badge bg-success">Dibaca</span>
             {% else %}
               <span class="badge bg-secondary">Belum</span>
             {% endif %}
           </td>
           <td>{{ row.created_at }}</td>
           <td>
             <a href="{{ url_for('edit_laporan', laporan_id=row.id) }}" class="btn btn-sm btn-outline-warning">Edit</a>
             <a href="{{ url_for('hapus_laporan', laporan_id=row.id) }}" class="btn btn-sm btn-outline-danger"
                onclick="return confirm('Yakin ingin menghapus?')">Hapus</a>
           </td>
         </tr>
       {% else %}
         <tr><td colspan="7" class="text-center py-3 text-muted">Belum ada laporan.</td></tr>
       {% endfor %}
       </tbody>
     </table>
   </div></div>
   """

   return render_page("Laporan Saya", inner, laporan=laporan)


# =====================================================================
# TAMBAH LAPORAN SECURITY
# =====================================================================
@app.route("/laporan/tambah", methods=["GET", "POST"])
@login_required
@role_required("security")
def tambah_laporan():
   today = date.today()

   if request.method == "POST":
       tanggal = date.fromisoformat(request.form["tanggal"])
       if tanggal != today:
           flash("Laporan hanya untuk tanggal hari ini.", "danger")
           return redirect(url_for("tambah_laporan"))

       judul = request.form["judul"].strip()
       detail = request.form["detail"].strip()
       catatan = request.form.get("catatan_khusus", "").strip()
       tingkat = request.form["tingkat_perhatian"]

       foto_nama = None
       foto = request.files.get("foto")
       if foto and foto.filename:
           filename = secure_filename(foto.filename)
           foto.save(os.path.join(UPLOAD_FOLDER, filename))
           foto_nama = filename

       conn = get_db()
       cur = conn.cursor()
       cur.execute("""
           INSERT INTO laporan(
               tanggal, security_id, judul, detail, catatan_khusus,
               tingkat_perhatian, status_dibaca, supervisor_id, feedback, created_at
           ) VALUES (%s, %s, %s, %s, %s, %s, 0, NULL, NULL, NOW())
       """, (tanggal, session["user_id"], judul, detail, catatan, tingkat))
       conn.commit()
       conn.close()

       flash("Laporan berhasil dibuat.", "success")
       return redirect(url_for("list_laporan_saya"))

   inner = """
   <h2>Buat Laporan</h2>

   <div class="card"><div class="card-body">
   <form method="post" enctype="multipart/form-data" class="row g-3">

     <div class="col-md-4">
       <label>Tanggal</label>
       <input type="date" name="tanggal" class="form-control" value="{{ today }}" readonly>
     </div>

     <div class="col-12">
       <label>Judul</label>
       <input class="form-control" name="judul" required>
     </div>

     <div class="col-12">
       <label>Detail</label>
       <textarea class="form-control" name="detail" rows="4" required></textarea>
     </div>

     <div class="col-12">
       <label>Catatan Khusus</label>
       <textarea class="form-control" name="catatan_khusus" rows="3"></textarea>
     </div>

     <div class="col-md-4">
       <label>Tingkat Perhatian</label>
       <select class="form-select" name="tingkat_perhatian">
         <option value="merah">Merah</option>
         <option value="kuning">Kuning</option>
         <option value="hijau" selected>Hijau</option>
       </select>
     </div>

     <div class="col-md-8">
       <label>Foto (opsional)</label>
       <input type="file" class="form-control" name="foto">
     </div>

     <div class="col-12 mt-3">
       <button class="btn btn-primary btn-rounded">Simpan</button>
       <a href="{{ url_for('list_laporan_saya') }}" class="btn btn-outline-secondary btn-rounded">Batal</a>
     </div>

   </form>
   </div></div>
   """

   return render_page("Tambah Laporan", inner, today=today.isoformat())


# =====================================================================
# EDIT LAPORAN SECURITY
# =====================================================================
@app.route("/laporan/edit/<int:laporan_id>", methods=["GET", "POST"])
@login_required
@role_required("security")
def edit_laporan(laporan_id):
   conn = get_db()
   cur = conn.cursor()

   cur.execute("SELECT * FROM laporan WHERE id=%s AND security_id=%s", (laporan_id, session["user_id"]))
   laporan = cur.fetchone()

   if not laporan:
       flash("Laporan tidak ditemukan.", "danger")
       return redirect(url_for("list_laporan_saya"))

   if request.method == "POST":
       judul = request.form["judul"].strip()
       detail = request.form["detail"].strip()
       catatan = request.form.get("catatan_khusus", "").strip()
       tingkat = request.form["tingkat_perhatian"]

       cur.execute("""
           UPDATE laporan
           SET judul=%s, detail=%s, catatan_khusus=%s, tingkat_perhatian=%s
           WHERE id=%s
       """, (judul, detail, catatan, tingkat, laporan_id))
       conn.commit()
       conn.close()

       flash("Laporan berhasil diupdate.", "success")
       return redirect(url_for("list_laporan_saya"))

   conn.close()

   inner = """
   <h2>Edit Laporan</h2>
   <div class="card"><div class="card-body">

     <form method="post" class="row g-3">

       <div class="col-md-4">
         <label>Tanggal</label>
         <input class="form-control" value="{{ laporan.tanggal }}" readonly>
       </div>

       <div class="col-12">
         <label>Judul</label>
         <input class="form-control" name="judul" value="{{ laporan.judul }}" required>
       </div>

       <div class="col-12">
         <label>Detail</label>
         <textarea class="form-control" rows="4" name="detail">{{ laporan.detail }}</textarea>
       </div>

       <div class="col-12">
         <label>Catatan Khusus</label>
         <textarea class="form-control" rows="3" name="catatan_khusus">{{ laporan.catatan_khusus or '' }}</textarea>
       </div>

       <div class="col-md-4">
         <label>Tingkat Perhatian</label>
         <select class="form-select" name="tingkat_perhatian">
           <option value="merah"  {{ 'selected' if laporan.tingkat_perhatian=='merah' else '' }}>Merah</option>
           <option value="kuning" {{ 'selected' if laporan.tingkat_perhatian=='kuning' else '' }}>Kuning</option>
           <option value="hijau"  {{ 'selected' if laporan.tingkat_perhatian=='hijau' else '' }}>Hijau</option>
         </select>
       </div>

       <div class="col-12 mt-3">
         <button class="btn btn-primary btn-rounded">Simpan</button>
         <a href="{{ url_for('list_laporan_saya') }}" class="btn btn-outline-secondary btn-rounded">Batal</a>
       </div>

     </form>

   </div></div>
   """

   return render_page("Edit Laporan", inner, laporan=laporan)


# =====================================================================
# HAPUS LAPORAN SECURITY
# =====================================================================
@app.route("/laporan/hapus/<int:laporan_id>")
@login_required
@role_required("security")
def hapus_laporan(laporan_id):
   conn = get_db()
   cur = conn.cursor()
   cur.execute("DELETE FROM laporan WHERE id=%s AND security_id=%s", (laporan_id, session["user_id"]))
   conn.commit()
   conn.close()

   flash("Laporan dihapus.", "info")
   return redirect(url_for("list_laporan_saya"))


# =====================================================================
# SUPERVISOR LIST LAPORAN
# =====================================================================
@app.route("/laporan")
@login_required
@role_required("supervisor")
def list_laporan_supervisor():
   conn = get_db()
   cur = conn.cursor()

   cur.execute("""
       SELECT l.*, u.username AS nama_security
       FROM laporan l
       JOIN users u ON u.id = l.security_id
       ORDER BY l.created_at DESC
   """)
   laporan = cur.fetchall()
   conn.close()

   inner = """
   <h2>Semua Laporan</h2>

   <div class="card"><div class="card-body table-responsive">
     <table class="table table-hover">
       <thead>
         <tr>
           <th>ID</th><th>Tanggal</th><th>Petugas</th><th>Judul</th>
           <th>Tingkat</th><th>Status</th><th>Dibuat</th><th>Aksi</th>
         </tr>
       </thead>
       <tbody>
       {% for row in laporan %}
         <tr>
           <td>#{{ row.id }}</td>
           <td>{{ row.tanggal }}</td>
           <td>{{ row.nama_security }}</td>
           <td>{{ row.judul }}</td>

           <td>
             {% if row.tingkat_perhatian=='merah' %}
               <span class="badge bg-danger">Merah</span>
             {% elif row.tingkat_perhatian=='kuning' %}
               <span class="badge bg-warning text-dark">Kuning</span>
             {% else %}
               <span class="badge bg-success">Hijau</span>
             {% endif %}
           </td>

           <td>
             {% if row.status_dibaca %}
               <span class="badge bg-success">Dibaca</span>
             {% else %}
               <span class="badge bg-secondary">Belum</span>
             {% endif %}
           </td>

           <td>{{ row.created_at }}</td>

           <td>
             <a href="{{ url_for('detail_laporan', laporan_id=row.id) }}" class="btn btn-sm btn-outline-primary">Detail</a>
           </td>
         </tr>
       {% else %}
         <tr><td colspan="8" class="text-center py-3 text-muted">Belum ada laporan.</td></tr>
       {% endfor %}
       </tbody>
     </table>
   </div></div>
   """

   return render_page("Semua Laporan", inner, laporan=laporan)


# =====================================================================
# DETAIL LAPORAN + FEEDBACK SUPERVISOR
# =====================================================================
@app.route("/laporan/detail/<int:laporan_id>", methods=["GET", "POST"])
@login_required
@role_required("supervisor")
def detail_laporan(laporan_id):
   conn = get_db()
   cur = conn.cursor()


   cur.execute("""
       SELECT l.*, u.username AS nama_security
       FROM laporan l
       JOIN users u ON u.id = l.security_id
       WHERE l.id=%s
   """, (laporan_id,))
   laporan = cur.fetchone()

   if not laporan:
       flash("Laporan tidak ditemukan.", "danger")
       return redirect(url_for("list_laporan_supervisor"))

   if request.method == "POST":
       feedback = request.form.get("feedback", "").strip()
       now = datetime.now()

       cur.execute("""
           UPDATE laporan
           SET feedback=%s, supervisor_id=%s, waktu_feedback=%s
           WHERE id=%s
       """, (feedback, session["user_id"], now, laporan_id))
       conn.commit()

       flash("Feedback disimpan.", "success")

   # Mark as read
   if laporan["status_dibaca"] == 0:
       now = datetime.now()
       cur.execute("""
           UPDATE laporan
           SET status_dibaca=1, supervisor_id=%s, waktu_dibaca=%s
           WHERE id=%s
       """, (session["user_id"], now, laporan_id))
       conn.commit()

   # Refresh data
   cur.execute("""
       SELECT l.*, u.username AS nama_security
       FROM laporan l
       JOIN users u ON u.id=l.security_id
       WHERE l.id=%s
   """, (laporan_id,))
   laporan = cur.fetchone()

   conn.close()

   inner = """
   <h2>Detail Laporan</h2>

   <div class="card mb-4"><div class="card-body">
     <strong>ID:</strong> #{{ laporan.id }}<br>
     <strong>Tanggal:</strong> {{ laporan.tanggal }}<br>
     <strong>Petugas:</strong> {{ laporan.nama_security }}<br><br>

     <strong>Judul:</strong><br>{{ laporan.judul }}<br><br>
     <strong>Detail:</strong><br>{{ laporan.detail }}<br><br>
     <strong>Catatan Khusus:</strong><br>{{ laporan.catatan_khusus or '-' }}
   </div></div>

   <div class="card"><div class="card-body">
     <h4>Feedback Supervisor</h4>
     <form method="post">
       <textarea class="form-control" name="feedback" rows="4">{{ laporan.feedback or '' }}</textarea>
       <button class="btn btn-primary btn-rounded mt-3">Simpan</button>
       <a href="{{ url_for('list_laporan_supervisor') }}" class="btn btn-outline-secondary btn-rounded mt-3">Kembali</a>
     </form>
   </div></div>
   """

   return render_page("Detail Laporan", inner, laporan=laporan)


# =====================================================================
# DASHBOARD SUPERVISOR
# =====================================================================
@app.route("/dashboard")
@login_required
@role_required("supervisor")
def dashboard():

   today = date.today()
   start = request.args.get("start") or (today - timedelta(days=7)).isoformat()
   end   = request.args.get("end") or today.isoformat()

   conn = get_db()
   cur = conn.cursor()


   # Total laporan
   cur.execute("SELECT COUNT(*) AS total FROM laporan WHERE tanggal BETWEEN %s AND %s", (start, end))
   total = cur.fetchone()["total"]

   # Rekap tingkat perhatian
   cur.execute("""
       SELECT tingkat_perhatian, COUNT(*) AS jumlah
       FROM laporan
       WHERE tanggal BETWEEN %s AND %s
       GROUP BY tingkat_perhatian
   """, (start, end))
   rows = cur.fetchall()

   merah = kuning = hijau = 0
   for r in rows:
       if r["tingkat_perhatian"] == "merah": merah = r["jumlah"]
       elif r["tingkat_perhatian"] == "kuning": kuning = r["jumlah"]
       elif r["tingkat_perhatian"] == "hijau":  hijau = r["jumlah"]

   # Laporan terlambat
   cur.execute("""
       SELECT tanggal AS tgl_kejadian, DATE(created_at) AS tgl_buat, COUNT(*) AS jumlah
       FROM laporan
       WHERE tanggal BETWEEN %s AND %s
       AND DATE(created_at) <> tanggal
       GROUP BY tanggal, DATE(created_at)
       ORDER BY tanggal DESC
   """, (start, end))
   terlambat = cur.fetchall()

   # Rata-rata respon
   cur.execute("""
       SELECT AVG(TIMESTAMPDIFF(MINUTE, created_at, waktu_dibaca)) AS rata
       FROM laporan
       WHERE waktu_dibaca IS NOT NULL AND tanggal BETWEEN %s AND %s
   """, (start, end))
   avg_respon = cur.fetchone()["rata"]

   conn.close()

   inner = """
   <h2>Dashboard</h2>

   <form method="get" class="row g-3 mb-4">
     <div class="col-md-3">
       <label>Dari</label>
       <input type="date" name="start" class="form-control" value="{{ start }}">
     </div>
     <div class="col-md-3">
       <label>Sampai</label>
       <input type="date" name="end" class="form-control" value="{{ end }}">
     </div>
     <div class="col-md-3 align-self-end">
       <button class="btn btn-primary btn-rounded">Terapkan</button>
     </div>
   </form>

   <div class="row g-3 mb-4">
     <div class="col-md-3">
       <div class="card text-white bg-primary">
         <div class="card-body">
           <h6>Total Laporan</h6>
           <p class="display-6">{{ total }}</p>
         </div>
       </div>
     </div>

     <div class="col-md-4">
       <div class="card"><div class="card-body">
         <h6>Tingkat Perhatian</h6>
         <ul class="list-unstyled mb-0">
           <li>🔴 Merah: <strong>{{ merah }}</strong></li>
           <li>🟡 Kuning: <strong>{{ kuning }}</strong></li>
           <li>🟢 Hijau: <strong>{{ hijau }}</strong></li>
         </ul>
       </div></div>
     </div>

     <div class="col-md-3">
       <div class="card"><div class="card-body">
         <h6>Rata-rata Respon</h6>
         {% if avg_respon %}
           <strong>{{ avg_respon|round(1) }}</strong> menit
         {% else %}
           <span class="text-muted">Belum ada data</span>
         {% endif %}
       </div></div>
     </div>
   </div>

   <h4>Keterlambatan Pelaporan</h4>
   <p class="small text-muted">Laporan yang dibuat tidak pada tanggal kejadian.</p>

   <div class="card"><div class="card-body p-0">
     <table class="table table-striped mb-0">
       <thead>
         <tr>
           <th>Tanggal Kejadian</th>
           <th>Tanggal Dibuat</th>
           <th>Jumlah</th>
         </tr>
       </thead>
       <tbody>
       {% if terlambat %}
         {% for row in terlambat %}
         <tr>
           <td>{{ row.tgl_kejadian }}</td>
           <td>{{ row.tgl_buat }}</td>
           <td>{{ row.jumlah }}</td>
         </tr>
         {% endfor %}
       {% else %}
         <tr><td colspan="3" class="text-center py-3 text-muted">Tidak ada laporan terlambat.</td></tr>
       {% endif %}
       </tbody>
     </table>
   </div></div>
   """

   return render_page(
       "Dashboard", inner,
       start=start, end=end,
       total=total,
       merah=merah, kuning=kuning, hijau=hijau,
       avg_respon=avg_respon,
       terlambat=terlambat
   )


# =====================================================================
# MAIN
# =====================================================================
if __name__ == "__main__":
   app.run(debug=True)
