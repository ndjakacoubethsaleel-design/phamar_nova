from flask import Flask, render_template, request, jsonify, session, redirect
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import random
import string

app = Flask(__name__)
app.config['SECRET_KEY'] = 'phamar_nova_secret_2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///phamar_nova.db'
app.config['UPLOAD_FOLDER'] = 'uploads/'

db = SQLAlchemy(app)

class Utilisateur(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    telephone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100))
    role = db.Column(db.String(20), nullable=False)
    mot_de_passe = db.Column(db.String(200))
    statut = db.Column(db.String(20), default='en_attente')
    date_inscription = db.Column(db.DateTime, default=datetime.utcnow)

class Pharmacie(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    utilisateur_id = db.Column(db.Integer, db.ForeignKey('utilisateur.id'))
    nom = db.Column(db.String(100), nullable=False)
    adresse = db.Column(db.String(200))
    quartier = db.Column(db.String(100))
    commune = db.Column(db.String(100))
    telephone = db.Column(db.String(20))
    email = db.Column(db.String(100))
    licence = db.Column(db.String(100))
    statut = db.Column(db.String(20), default='en_attente')
    date_inscription = db.Column(db.DateTime, default=datetime.utcnow)
    date_fin_gratuit = db.Column(db.DateTime)

class Livreur(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    utilisateur_id = db.Column(db.Integer, db.ForeignKey('utilisateur.id'))
    vehicule = db.Column(db.String(20))
    zone = db.Column(db.String(100))
    numero_paiement = db.Column(db.String(20))
    statut = db.Column(db.String(20), default='en_attente')
    disponible = db.Column(db.Boolean, default=True)

class Medicament(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    categorie = db.Column(db.String(50))
    ordonnance = db.Column(db.Boolean, default=False)

class Stock(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pharmacie_id = db.Column(db.Integer, db.ForeignKey('pharmacie.id'))
    medicament_id = db.Column(db.Integer, db.ForeignKey('medicament.id'))
    quantite = db.Column(db.Integer, default=0)
    prix = db.Column(db.Float)
    statut = db.Column(db.String(20), default='disponible')
    date_mise_a_jour = db.Column(db.DateTime, default=datetime.utcnow)

class Reservation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True)
    telephone_client = db.Column(db.String(20))
    pharmacie_id = db.Column(db.Integer, db.ForeignKey('pharmacie.id'))
    montant_total = db.Column(db.Float)
    duree = db.Column(db.Integer)
    date_expiration = db.Column(db.DateTime)
    statut = db.Column(db.String(20), default='active')
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

class Portefeuille(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    proprietaire_id = db.Column(db.Integer)
    type = db.Column(db.String(20))
    solde = db.Column(db.Float, default=0.0)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    portefeuille_id = db.Column(db.Integer, db.ForeignKey('portefeuille.id'))
    type = db.Column(db.String(10))
    montant = db.Column(db.Float)
    description = db.Column(db.String(200))
    date = db.Column(db.DateTime, default=datetime.utcnow)

def generer_code():
    chiffres = random.randint(1000, 9999)
    lettre = random.choice(string.ascii_uppercase)
    return f'PH-{lettre}{chiffres}'

def generer_mot_de_passe(role):
    chiffres = random.randint(1000, 9999)
    if role == 'pharmacie':
        return f'PH-{chiffres}-Nova'
    return f'LV-{chiffres}-Nova'

# ─── ROUTES CLIENT ─────────────────────────────────────

@app.route('/')
def accueil():
    return render_template('accueil.html')

@app.route('/resultats')
def resultats():
    return render_template('resultats.html')

@app.route('/reservation')
def reservation():
    return render_template('reservation.html')

@app.route('/api/reserver', methods=['POST'])
def api_reserver():
    data = request.json
    telephone = data.get('telephone')
    pharmacie_id = data.get('pharmacie_id', 1)
    montant = data.get('montant', 0)
    duree = data.get('duree', 60)
    code = generer_code()
    expiration = datetime.utcnow() + timedelta(minutes=duree)
    resa = Reservation(
        code=code,
        telephone_client=telephone,
        pharmacie_id=pharmacie_id,
        montant_total=montant,
        duree=duree,
        date_expiration=expiration
    )
    db.session.add(resa)
    db.session.commit()
    return jsonify({
        'success': True,
        'code': code,
        'expiration': expiration.strftime('%H:%M')
    })

# ─── ROUTES PHARMACIE ──────────────────────────────────

@app.route('/pharmacie/inscription', methods=['GET', 'POST'])
def pharmacie_inscription():
    if request.method == 'POST':
        data = request.form
        utilisateur = Utilisateur(
            nom=data.get('nomProprietaire'),
            telephone=data.get('telephone'),
            email=data.get('email'),
            role='pharmacie',
            statut='en_attente'
        )
        db.session.add(utilisateur)
        db.session.flush()
        fin_gratuit = datetime.utcnow() + timedelta(days=30)
        pharmacie = Pharmacie(
            utilisateur_id=utilisateur.id,
            nom=data.get('nomPharmacie'),
            adresse=data.get('adresse'),
            quartier=data.get('quartier'),
            commune=data.get('commune'),
            telephone=data.get('telephone'),
            email=data.get('email'),
            licence=data.get('licence'),
            statut='en_attente',
            date_fin_gratuit=fin_gratuit
        )
        db.session.add(pharmacie)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Demande envoyée !'})
    return render_template('pharmacie_inscription.html')

@app.route('/pharmacie/connexion', methods=['GET', 'POST'])
def pharmacie_connexion():
    if request.method == 'POST':
        data = request.json
        identifiant = data.get('identifiant')
        mot_de_passe = data.get('motDePasse')
        utilisateur = Utilisateur.query.filter(
            (Utilisateur.email == identifiant) |
            (Utilisateur.telephone == identifiant)
        ).first()
        if not utilisateur:
            return jsonify({'success': False, 'message': 'Compte introuvable'})
        if not utilisateur.mot_de_passe:
            return jsonify({'success': False, 'message': 'Compte non activé'})
        if not check_password_hash(utilisateur.mot_de_passe, mot_de_passe):
            return jsonify({'success': False, 'message': 'Mot de passe incorrect'})
        session['user_id'] = utilisateur.id
        session['role'] = utilisateur.role
        session['nom'] = utilisateur.nom
        return jsonify({'success': True})
    return render_template('pharmacie_connexion.html')

@app.route('/pharmacie/dashboard')
def pharmacie_dashboard():
    return render_template('pharmacie_dashboard.html',
                           nom=session.get('nom', 'Pharmacien'))

@app.route('/pharmacie/valider_code', methods=['POST'])
def valider_code():
    data = request.json
    code = data.get('code', '').strip().upper()
    resa = Reservation.query.filter_by(
        code=code, statut='active').first()
    if not resa:
        return jsonify({'success': False, 'message': 'Code invalide ou expiré'})
    if datetime.utcnow() > resa.date_expiration:
        resa.statut = 'expirée'
        db.session.commit()
        return jsonify({'success': False, 'message': 'Code expiré'})
    resa.statut = 'terminée'
    portefeuille = Portefeuille.query.filter_by(type='admin').first()
    if portefeuille:
        portefeuille.solde += 10
        t = Transaction(
            portefeuille_id=portefeuille.id,
            type='credit',
            montant=10,
            description=f'Commission {code}'
        )
        db.session.add(t)
    db.session.commit()
    return jsonify({'success': True, 'message': f'Code {code} validé !'})

@app.route('/pharmacie/deconnexion')
def pharmacie_deconnexion():
    session.clear()
    return redirect('/pharmacie/connexion')

# ─── ROUTES LIVREUR ────────────────────────────────────

@app.route('/livreur/inscription', methods=['GET', 'POST'])
def livreur_inscription():
    if request.method == 'POST':
        data = request.form
        utilisateur = Utilisateur(
            nom=data.get('nom'),
            telephone=data.get('telephone'),
            email=data.get('email'),
            role='livreur',
            statut='en_attente'
        )
        db.session.add(utilisateur)
        db.session.flush()
        livreur = Livreur(
            utilisateur_id=utilisateur.id,
            vehicule=data.get('vehicule'),
            zone=data.get('zone'),
            numero_paiement=data.get('numeroPaiement'),
            statut='en_attente'
        )
        db.session.add(livreur)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Demande envoyée !'})
    return render_template('livreur_inscription.html')

@app.route('/livreur/connexion', methods=['GET', 'POST'])
def livreur_connexion():
    if request.method == 'POST':
        data = request.json
        identifiant = data.get('identifiant')
        mot_de_passe = data.get('motDePasse')
        utilisateur = Utilisateur.query.filter(
            (Utilisateur.telephone == identifiant)
        ).first()
        if not utilisateur:
            return jsonify({'success': False, 'message': 'Compte introuvable'})
        if not utilisateur.mot_de_passe:
            return jsonify({'success': False, 'message': 'Compte non activé'})
        if not check_password_hash(utilisateur.mot_de_passe, mot_de_passe):
            return jsonify({'success': False, 'message': 'Mot de passe incorrect'})
        session['user_id'] = utilisateur.id
        session['role'] = utilisateur.role
        session['nom'] = utilisateur.nom
        return jsonify({'success': True})
    return render_template('livreur_connexion.html')

@app.route('/livreur/dashboard')
def livreur_dashboard():
    return render_template('livreur_dashboard.html',
                           nom=session.get('nom', 'Livreur'))

# ─── ROUTES ADMIN ──────────────────────────────────────

@app.route('/admin')
def admin_dashboard():
    pharmacies = Pharmacie.query.all()
    livreurs = Livreur.query.all()
    portefeuille = Portefeuille.query.filter_by(type='admin').first()
    solde = portefeuille.solde if portefeuille else 0
    return render_template('admin_dashboard.html',
                           pharmacies=pharmacies,
                           livreurs=livreurs,
                           solde=solde)

@app.route('/admin/valider_pharmacie/<int:id>', methods=['POST'])
def valider_pharmacie(id):
    pharmacie = Pharmacie.query.get(id)
    utilisateur = Utilisateur.query.get(pharmacie.utilisateur_id)
    mot_de_passe = generer_mot_de_passe('pharmacie')
    utilisateur.mot_de_passe = generate_password_hash(mot_de_passe)
    utilisateur.statut = 'actif'
    pharmacie.statut = 'actif'
    db.session.commit()
    return jsonify({
        'success': True,
        'mot_de_passe': mot_de_passe,
        'message': f'Validée ! Mot de passe : {mot_de_passe}'
    })

@app.route('/admin/refuser_pharmacie/<int:id>', methods=['POST'])
def refuser_pharmacie(id):
    pharmacie = Pharmacie.query.get(id)
    utilisateur = Utilisateur.query.get(pharmacie.utilisateur_id)
    pharmacie.statut = 'refusé'
    utilisateur.statut = 'refusé'
    db.session.commit()
    return jsonify({'success': True, 'message': 'Pharmacie refusée'})

@app.route('/admin/valider_livreur/<int:id>', methods=['POST'])
def valider_livreur(id):
    livreur = Livreur.query.get(id)
    utilisateur = Utilisateur.query.get(livreur.utilisateur_id)
    mot_de_passe = generer_mot_de_passe('livreur')
    utilisateur.mot_de_passe = generate_password_hash(mot_de_passe)
    utilisateur.statut = 'actif'
    livreur.statut = 'actif'
    db.session.commit()
    return jsonify({
        'success': True,
        'mot_de_passe': mot_de_passe,
        'message': f'Validé ! Mot de passe : {mot_de_passe}'
    })

# ─── LANCEMENT ─────────────────────────────────────────

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        if not Portefeuille.query.filter_by(type='admin').first():
            p = Portefeuille(proprietaire_id=1, type='admin', solde=0.0)
            db.session.add(p)
            db.session.commit()
    app.run(debug=True)
