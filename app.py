from werkzeug.security import check_password_hash, generate_password_hash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask import Flask, redirect, render_template, request, session, url_for
import mysql.connector
from functools import wraps

app = Flask(__name__)
app.secret_key = 'depo_sistemi'

limiter = Limiter(
    key_func=get_remote_address, 
    app=app,
    storage_uri="memory://", 
)

def baglanti_olustur():
    conn = mysql.connector.connect(
        host='localhost',
        user='root',          
        password='1234',    
        database='product_table' 
    )
    return conn

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def login():
    hata = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = baglanti_olustur()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM kullaniciBilgisi WHERE username = %s", (username,))
        kullanici = cursor.fetchone()
        cursor.close()
        conn.close()

        if kullanici and check_password_hash(kullanici['password'], password):
            session['username'] = kullanici['username']
            return redirect(url_for('ana_sayfa'))
        else:
            hata = "Hatalı kullanıcı adı veya şifre!"
            
    return render_template('login.html', hata=hata)
    

@app.route('/')
@login_required
def ana_sayfa():
    arama_sorgusu = request.args.get('arama', '').strip()
    
    conn = baglanti_olustur()
    cursor = conn.cursor(dictionary=True)
    
    if arama_sorgusu:
        cursor.execute("""SELECT * FROM urunListesi WHERE `Ürün Açıklama` LIKE %s OR ID = %s ORDER BY Çekmece""", (f"%{arama_sorgusu}%", arama_sorgusu if arama_sorgusu.isdigit() else 0))
    else:
        cursor.execute("SELECT * FROM urunListesi ORDER BY Çekmece") 
        
    tum_urunler = cursor.fetchall()
    
    cekmece_gruplari = {}
    for urun in tum_urunler:
        cekmece_adi = urun['Çekmece']
        if cekmece_adi not in cekmece_gruplari:
            cekmece_gruplari[cekmece_adi] = []
        cekmece_gruplari[cekmece_adi].append(urun)

    cursor.execute("SELECT * FROM urunListesi WHERE Adet = 0")
    bitenler = cursor.fetchall()

    cursor.execute("SELECT * FROM urunListesi WHERE Adet > 0 AND Adet <= 5")
    azalanlar = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('index.html', cekmeceler=cekmece_gruplari, bitenler=bitenler, azalanlar=azalanlar, aktif_kullanici=session.get('username'), departman=session.get('department'),arama_sorgusu=arama_sorgusu)

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('department', None) 
    return redirect(url_for('login'))

@app.route('/urun/<int:id>', methods=['GET', 'POST'])
@login_required
def urun_detay(id):
    conn = baglanti_olustur()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        islem_turu = request.form['islem_turu']
        miktar = int(request.form['miktar'])
        
        kullanici = session.get('username') 

        if islem_turu == 'ekle':
            cursor.execute("UPDATE urunListesi SET Adet = Adet + %s WHERE ID = %s", (miktar, id))
            islem_kaydi = f"+{miktar} "
        elif islem_turu == 'cikar':
            cursor.execute("UPDATE urunListesi SET Adet = Adet - %s WHERE ID = %s", (miktar, id))
            islem_kaydi = f"-{miktar} "

        cursor.execute("INSERT INTO islemler (username, urunID, islem) VALUES (%s, %s, %s)", 
                       (kullanici, id, islem_kaydi))
        conn.commit()

        return redirect(url_for('urun_detay', id=id))
    
    cursor.execute("SELECT * FROM urunListesi WHERE ID = %s", (id,))
    urun = cursor.fetchone()

    cursor.execute("SELECT * FROM islemler WHERE urunID = %s ORDER BY ID DESC", (id,))
    gecmis_islemler = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('detay.html', urun=urun, islemler=gecmis_islemler)

if __name__ == '__main__':  
    app.run(debug=True)