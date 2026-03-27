import os
from datetime import datetime
from flask import Flask, request, redirect, render_template_string, session
from flask_sqlalchemy import SQLAlchemy
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.pdfgen import canvas

app = Flask(__name__)
app.secret_key = "conceitos_multiverso_123"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "db")
STATIC_PATH = os.path.join(BASE_DIR, "static")

os.makedirs(DB_PATH, exist_ok=True)
os.makedirs(STATIC_PATH, exist_ok=True)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(DB_PATH, "erp.db")
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ================= MODELOS =================
class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(50), unique=True)
    senha = db.Column(db.String(100))

class Cliente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100))
    cpf = db.Column(db.String(50))
    telefone = db.Column(db.String(20))
    endereco = db.Column(db.String(200))

class Produto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100))
    compra = db.Column(db.Float)
    venda = db.Column(db.Float)
    quantidade = db.Column(db.Integer)

class Servico(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100))
    valor = db.Column(db.Float)

class Movimento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    produto = db.Column(db.String(100))
    tipo = db.Column(db.String(20))
    quantidade = db.Column(db.Float)
    data = db.Column(db.DateTime, default=datetime.utcnow)

class Orcamento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cliente = db.Column(db.String(100))
    tipo = db.Column(db.String(50))
    valor_total = db.Column(db.Float)

class ItemOrcamento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    orcamento_id = db.Column(db.Integer)
    nome = db.Column(db.String(100))
    quantidade = db.Column(db.Float)
    tipo = db.Column(db.String(20))

with app.app_context():
    db.create_all()
    if not Usuario.query.first():
        db.session.add(Usuario(usuario="admin", senha="123"))
        db.session.commit()

TIPOS = ["Estático","Flexível","Contínuo","Base Zero","Incremental","Ajustado","Matricial"]

# ================= PROTEÇÃO =================
def protegido():
    return "user" in session

# ================= LAYOUT =================
def layout(c):
    return f"""
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
    body{{margin:0;font-family:Arial;background:#f4f6f9}}
    .menu{{width:220px;background:#111;color:white;height:100vh;position:fixed;padding:15px}}
    .menu a{{display:block;padding:10px;color:#ccc;text-decoration:none}}
    .menu a:hover{{background:#22c55e;color:black}}
    .conteudo{{margin-left:240px;padding:15px}}
    input,select{{padding:10px;margin:5px 0;width:100%}}
    button{{padding:10px;background:#22c55e;color:white;border:none;width:100%}}
    table{{width:100%;border-collapse:collapse}}
    td,th{{border:1px solid #ccc;padding:8px}}
    @media(max-width:768px){{
        .menu{{position:relative;width:100%;height:auto}}
        .conteudo{{margin-left:0}}
    }}
    </style>
    </head>
    <body>

    <div class="menu">
    <h2>🚀 Conceitos Multiverso</h2>
    <a href="/">Dashboard</a>
    <a href="/clientes">Clientes</a>
    <a href="/estoque">Estoque</a>
    <a href="/servicos">Serviços</a>
    <a href="/orcamentos">Orçamentos</a>
    <a href="/orcamento/novo">Novo Orçamento</a>
    <a href="/movimentos">Movimentos</a>
    <a href="/financeiro">Financeiro</a>
    <a href="/logout">Sair</a>
    </div>

    <div class="conteudo">{c}</div>
    </body>
    </html>
    """

# ================= LOGIN =================
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = Usuario.query.filter_by(usuario=request.form["user"]).first()
        if user and user.senha == request.form["senha"]:
            session["user"] = user.usuario
            return redirect("/")
    return layout("""
    <h2>Login</h2>
    <form method='post'>
    <input name='user' placeholder='Usuário'>
    <input name='senha' type='password' placeholder='Senha'>
    <button>Entrar</button>
    </form>
    """)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ================= DASHBOARD =================
@app.route("/")
def dashboard():
    if not protegido(): return redirect("/login")

    valores = [o.valor_total for o in Orcamento.query.all()]
    if valores:
        plt.figure()
        plt.plot(valores)
        plt.savefig(os.path.join(STATIC_PATH, "grafico.png"))
        plt.close()

    return layout("<h2>Dashboard</h2><img src='/static/grafico.png'>")

# ================= CLIENTES =================
@app.route("/clientes", methods=["GET","POST"])
def clientes():
    if not protegido(): return redirect("/login")

    if request.method=="POST":
        db.session.add(Cliente(
            nome=request.form["nome"],
            cpf=request.form["cpf"],
            telefone=request.form["tel"],
            endereco=request.form["end"]
        ))
        db.session.commit()

    lista=Cliente.query.all()
    linhas="".join([f"<tr><td>{c.nome}</td><td>{c.telefone}</td></tr>" for c in lista])

    return layout(f"""
    <h2>Clientes</h2>
    <form method='post'>
    <input name='nome'><input name='cpf'><input name='tel'><input name='end'>
    <button>Salvar</button>
    </form>
    <table>{linhas}</table>
    """)

# ================= ESTOQUE =================
@app.route("/estoque", methods=["GET","POST"])
def estoque():
    if not protegido(): return redirect("/login")

    if request.method=="POST":
        db.session.add(Produto(
            nome=request.form["nome"],
            compra=float(request.form["compra"]),
            venda=float(request.form["venda"]),
            quantidade=int(request.form["qtd"])
        ))
        db.session.commit()

    produtos=Produto.query.all()
    linhas="".join([f"<tr><td>{p.nome}</td><td>{p.quantidade}</td></tr>" for p in produtos])

    return layout(f"""
    <h2>Estoque</h2>
    <form method='post'>
    <input name='nome'><input name='compra'><input name='venda'><input name='qtd'>
    <button>Salvar</button>
    </form>
    <table>{linhas}</table>
    """)

# ================= SERVIÇOS =================
@app.route("/servicos", methods=["GET","POST"])
def servicos():
    if not protegido(): return redirect("/login")

    if request.method=="POST":
        db.session.add(Servico(nome=request.form["nome"], valor=float(request.form["valor"])))
        db.session.commit()

    lista=Servico.query.all()
    linhas="".join([f"<tr><td>{s.nome}</td><td>{s.valor}</td></tr>" for s in lista])

    return layout(f"""
    <h2>Serviços</h2>
    <form method='post'>
    <input name='nome'><input name='valor'>
    <button>Salvar</button>
    </form>
    <table>{linhas}</table>
    """)

# ================= ORÇAMENTO =================
@app.route("/orcamento/novo", methods=["GET","POST"])
def novo_orcamento():
    if not protegido(): return redirect("/login")

    produtos = Produto.query.all()
    servicos = Servico.query.all()

    if request.method == "POST":
        total = 0
        orc = Orcamento(cliente=request.form["cliente"], tipo=request.form["tipo"], valor_total=0)
        db.session.add(orc)
        db.session.flush()

        itens = request.form.getlist("item_nome")
        tipos = request.form.getlist("item_tipo")
        qtds = request.form.getlist("item_qtd")

        for nome, tipo, qtd in zip(itens, tipos, qtds):
            qtd = float(qtd)

            if tipo == "produto":
                p = Produto.query.filter_by(nome=nome).first()
                if p:
                    total += qtd * p.venda
                    p.quantidade -= qtd
            else:
                s = Servico.query.filter_by(nome=nome).first()
                if s:
                    total += qtd * s.valor

        orc.valor_total = total
        db.session.commit()
        return redirect("/orcamentos")

    return layout(render_template_string("""
    <h2>Novo Orçamento</h2>
    <form method='post'>
    <input name='cliente'>
    <select name='tipo'>
    {% for t in tipos %}<option>{{t}}</option>{% endfor %}
    </select>

    <select id="lista">
    {% for p in produtos %}
    <option value="{{p.nome}}|produto">{{p.nome}}</option>
    {% endfor %}
    {% for s in servicos %}
    <option value="{{s.nome}}|servico">{{s.nome}}</option>
    {% endfor %}
    </select>

    <input id="qtd" type="number">
    <button type="button" onclick="addItem()">Adicionar</button>

    <div id="itens"></div>
    <button>Finalizar</button>
    </form>

    <script>
    function addItem(){
        let val = document.getElementById("lista").value.split("|");
        let nome = val[0];
        let tipo = val[1];
        let qtd = document.getElementById("qtd").value;

        let div = document.getElementById("itens");
        div.innerHTML += `
        <div>${nome} - ${qtd}
        <input type="hidden" name="item_nome" value="${nome}">
        <input type="hidden" name="item_tipo" value="${tipo}">
        <input type="hidden" name="item_qtd" value="${qtd}">
        </div>`;
    }
    </script>
    """, produtos=produtos, servicos=servicos, tipos=TIPOS))

# ================= ORÇAMENTOS =================
@app.route("/orcamentos")
def orcamentos():
    if not protegido(): return redirect("/login")

    lista=Orcamento.query.all()
    linhas="".join([f"<tr><td>{o.cliente}</td><td>{o.valor_total} <a href='/orcamento/pdf/{o.id}'>PDF</a></td></tr>" for o in lista])
    return layout(f"<h2>Orçamentos</h2><table>{linhas}</table>")

# ================= PDF =================
@app.route("/orcamento/pdf/<int:id>")
def pdf(id):
    if not protegido(): return redirect("/login")

    o = Orcamento.query.get(id)
    nome = f"orcamento_{id}.pdf"

    c = canvas.Canvas(nome)
    c.drawString(100, 800, "Conceitos Multiverso")
    c.drawString(100, 780, f"Cliente: {o.cliente}")
    c.drawString(100, 760, f"Valor: R$ {o.valor_total}")
    c.save()

    return f"PDF gerado: {nome}"

# ================= MOVIMENTOS =================
@app.route("/movimentos")
def movimentos():
    if not protegido(): return redirect("/login")

    lista=Movimento.query.all()
    linhas="".join([f"<tr><td>{m.produto}</td><td>{m.tipo}</td><td>{m.quantidade}</td></tr>" for m in lista])
    return layout(f"<h2>Movimentos</h2><table>{linhas}</table>")

# ================= FINANCEIRO =================
@app.route("/financeiro")
def financeiro():
    if not protegido(): return redirect("/login")

    total=sum([o.valor_total for o in Orcamento.query.all()])
    return layout(f"<h2>Total: R$ {total}</h2>")

# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)