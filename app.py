import os,sqlite3
from datetime import date,datetime,timedelta
from functools import wraps
from flask import Flask,render_template,request,redirect,url_for,session,flash,jsonify,g
from werkzeug.security import generate_password_hash,check_password_hash
app=Flask(__name__); app.secret_key=os.getenv("SECRET_KEY","troque-esta-chave")
DB="barbearia.db"
SERVICES=[("Corte masculino",25,30),("Degradê / fade",30,40),("Corte infantil",25,30),("Barba",15,20),("Corte + barba",35,50),("Sobrancelha",5,10),("Pigmentação temporária",20,20),("Pezinho",10,10),("Hidratação",25,30),("Platinado / luzes",100,120)]
def conn():
 if "db" not in g:
  g.db=sqlite3.connect(DB); g.db.row_factory=sqlite3.Row
 return g.db
@app.teardown_appcontext
def close(e=None):
 c=g.pop("db",None)
 if c:c.close()
def init():
 c=sqlite3.connect(DB); c.executescript("""
 CREATE TABLE IF NOT EXISTS services(id INTEGER PRIMARY KEY,name TEXT,price REAL,duration INTEGER,active INTEGER DEFAULT 1);
 CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY,customer TEXT,phone TEXT,day TEXT,hour TEXT,services TEXT,total REAL,payment TEXT,notes TEXT,status TEXT DEFAULT 'Agendado');
 CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
 CREATE TABLE IF NOT EXISTS blocked(id INTEGER PRIMARY KEY,day TEXT,hour TEXT,reason TEXT);
 CREATE TABLE IF NOT EXISTS admins(username TEXT PRIMARY KEY,password TEXT);
 """)
 if not c.execute("SELECT COUNT(*) FROM services").fetchone()[0]: c.executemany("INSERT INTO services(name,price,duration) VALUES(?,?,?)",SERVICES)
 for k,v in [("open","09:00"),("close","18:00"),("step","30")]:c.execute("INSERT OR IGNORE INTO settings VALUES(?,?)",(k,v))
 if not c.execute("SELECT COUNT(*) FROM admins").fetchone()[0]:c.execute("INSERT INTO admins VALUES(?,?)",(os.getenv("ADMIN_USER","dono"),generate_password_hash(os.getenv("ADMIN_PASSWORD","troque123"))))
 c.commit();c.close()
def val(k):return conn().execute("SELECT value FROM settings WHERE key=?",(k,)).fetchone()["value"]
def slots(day):
 try:
  if date.fromisoformat(day).weekday()==6:return []
  a=datetime.strptime(val("open"),"%H:%M");b=datetime.strptime(val("close"),"%H:%M");step=max(10,int(val("step")))
  all=[];x=a
  while x<b:all.append(x.strftime("%H:%M"));x+=timedelta(minutes=step)
  used={r[0] for r in conn().execute("SELECT hour FROM bookings WHERE day=? AND status!='Cancelado'",(day,))}
  used|={r[0] for r in conn().execute("SELECT hour FROM blocked WHERE day=?",(day,))}
  return [x for x in all if x not in used]
 except:return []
def login_required(f):
 @wraps(f)
 def w(*a,**kw):
  if not session.get("admin"):return redirect(url_for("login"))
  return f(*a,**kw)
 return w
@app.get("/")
def home():return render_template("index.html",services=conn().execute("SELECT * FROM services WHERE active=1 ORDER BY name").fetchall(),today=date.today().isoformat())
@app.get("/horarios")
def times():return jsonify(slots(request.args.get("data","")))
@app.post("/agendar")
def book():
 f=request.form; ids=f.getlist("service")
 if not all([f.get("customer"),f.get("phone"),f.get("day"),f.get("hour"),ids]) or f["hour"] not in slots(f.get("day","")):
  flash("Confira os dados e escolha um horário disponível.");return redirect(url_for("home"))
 marks=",".join("?"*len(ids)); ss=conn().execute(f"SELECT * FROM services WHERE active=1 AND id IN ({marks})",ids).fetchall()
 names=", ".join(x["name"] for x in ss);total=sum(x["price"] for x in ss)
 conn().execute("INSERT INTO bookings(customer,phone,day,hour,services,total,payment,notes) VALUES(?,?,?,?,?,?,?,?)",(f["customer"],f["phone"],f["day"],f["hour"],names,total,f.get("payment","Pix"),f.get("notes","")));conn().commit()
 return render_template("success.html",f=f,names=names,total=total)
@app.route("/admin/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  u=conn().execute("SELECT * FROM admins WHERE username=?",(request.form["username"],)).fetchone()
  if u and check_password_hash(u["password"],request.form["password"]):session["admin"]=u["username"];return redirect(url_for("admin"))
  flash("Usuário ou senha incorretos.")
 return render_template("login.html")
@app.get("/admin/sair")
def logout():session.clear();return redirect(url_for("home"))
@app.get("/admin")
@login_required
def admin():
 day=request.args.get("day",date.today().isoformat())
 return render_template("admin.html",day=day,bookings=conn().execute("SELECT * FROM bookings WHERE day=? ORDER BY hour",(day,)).fetchall(),services=conn().execute("SELECT * FROM services ORDER BY name").fetchall(),blocked=conn().execute("SELECT * FROM blocked WHERE day=?",(day,)).fetchall(),opening=val("open"),closing=val("close"),step=val("step"))
@app.post("/admin/status/<int:i>")
@login_required
def status(i):
 conn().execute("UPDATE bookings SET status=? WHERE id=?",(request.form["status"],i));conn().commit();return redirect(url_for("admin",day=request.form["day"]))
@app.post("/admin/service")
@login_required
def service():
 f=request.form
 try:
  if f.get("id"):conn().execute("UPDATE services SET name=?,price=?,duration=? WHERE id=?",(f["name"],f["price"],f["duration"],f["id"]))
  else:conn().execute("INSERT INTO services(name,price,duration) VALUES(?,?,?)",(f["name"],f["price"],f["duration"]))
  conn().commit()
 except:flash("Confira os dados do serviço.")
 return redirect(url_for("admin"))
@app.post("/admin/toggle/<int:i>")
@login_required
def toggle(i):conn().execute("UPDATE services SET active=1-active WHERE id=?",(i,));conn().commit();return redirect(url_for("admin"))
@app.post("/admin/block")
@login_required
def block():
 f=request.form;conn().execute("INSERT INTO blocked(day,hour,reason) VALUES(?,?,?)",(f["day"],f["hour"],f.get("reason","")));conn().commit();return redirect(url_for("admin",day=f["day"]))
@app.post("/admin/unblock/<int:i>")
@login_required
def unblock(i):
 d=request.form["day"];conn().execute("DELETE FROM blocked WHERE id=?",(i,));conn().commit();return redirect(url_for("admin",day=d))
@app.post("/admin/hours")
@login_required
def hours():
 f=request.form
 if f["open"]<f["close"]:
  for k,v in [("open",f["open"]),("close",f["close"]),("step",f["step"])]:conn().execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(k,v))
  conn().commit()
 return redirect(url_for("admin"))
@app.post("/admin/password")
@login_required
def password():
 row=conn().execute("SELECT * FROM admins WHERE username=?",(session["admin"],)).fetchone();new=request.form["new"]
 if check_password_hash(row["password"],request.form["old"]) and len(new)>=8:
  conn().execute("UPDATE admins SET password=? WHERE username=?",(generate_password_hash(new),session["admin"]));conn().commit();flash("Senha alterada.")
 else:flash("Senha atual incorreta ou nova senha muito curta.")
 return redirect(url_for("admin"))
init()

if __name__ == "__main__":
    app.run(debug=False)
 
