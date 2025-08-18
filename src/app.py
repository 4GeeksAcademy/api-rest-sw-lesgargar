"""
This module takes care of starting the API Server, Loading the DB and Adding the endpoints
"""
import os
from flask import Flask, request, jsonify, url_for
from flask_migrate import Migrate
from flask_swagger import swagger
from flask_cors import CORS
from utils import APIException, generate_sitemap
from admin import setup_admin
from models import db, User
# from models import Person

from models import db, Planet, Character, FavoriteCharacter, FavoritePlanet


app = Flask(__name__)
app.url_map.strict_slashes = False

db_url = os.getenv("DATABASE_URL")
if db_url is not None:
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url.replace(
        "postgres://", "postgresql://")
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:////tmp/test.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

MIGRATE = Migrate(app, db)
db.init_app(app)
CORS(app)
setup_admin(app)

# Handle/serialize errors like a JSON object


@app.errorhandler(APIException)
def handle_invalid_usage(error):
    return jsonify(error.to_dict()), error.status_code

# generate sitemap with all your endpoints


@app.route('/')
def sitemap():
    return generate_sitemap(app)


@app.route('/users', methods=['GET'])
def get_users():
    users = db.session.execute(db.select(User)).scalars().all()
    return jsonify([u.serialize() for u in users]), 200


@app.route("/planets", methods=['GET'])
def handle_planets():
    planets = db.session.execute(db.select(Planet)).scalars().all()
    # con esto serializa los planets y los formatea en json
    return jsonify([p.serialize() for p in planets]), 200


@app.route("/planets/<int:planet_id>", methods=['GET'])
def get_one_planet(planet_id):
    planet = db.session.execute(db.select(Planet).where(
        Planet.id == planet_id)).scalar_one_or_none()
    if planet is None:
        return jsonify({"Msg": "Planet not found"}), 404
    return jsonify(planet.serialize()), 200


@app.route("/characters", methods=['GET'])
def handle_characters():
    characters = db.session.execute(db.select(Character)).scalars().all()
    return jsonify([c.serialize() for c in characters]), 200


@app.route("/characters/<int:character_id>", methods=['GET'])
def get_one_character(character_id):
    character = db.session.execute(db.select(Character).where(
        Character.id == character_id
    )).scalar_one_or_none()
    if character is None:
        return jsonify({"msg": "Character not found"}), 404
    return jsonify(character.serialize()), 200


@app.route("/users/favorites/<int:user_id>", methods=['GET'])
def get_favorites(user_id):
    user = db.session.execute(db.select(User).where(
        User.id == user_id)).scalar_one_or_none()
    if not user:
        return jsonify({"msg": "User not found"}), 404

    planets = [fp.planet.serialize() for fp in user.favorite_planets]
    characters = [fc.character.serialize() for fc in user.favorite_characters]
    return jsonify({
        "user_id": user.id,
        "favorites": {
            "planets": planets,
            "characters": characters
        }
    }), 200


@app.route("/favorite/planet/<int:planet_id>", methods=['POST'])
def add_favorite_planet(planet_id):
    data = request.get_json()  # trata el contendio como un json
    user_id = data.get("user_id")

    # valida que exista tanto el user como el planet
    user = db.session.get(User, user_id)
    planet = db.session.get(Planet, planet_id)
    if not user or not planet:
        return jsonify({"msj": "user or planet not found"}), 404

    # valida que no sea ya existente en favorite y si si regresa error
    exists = db.session.execute(db.select(FavoritePlanet).filter_by(
        user_id=user_id, planet_id=planet_id)).scalar_one_or_none()
    if exists:
        return jsonify({"msg": "Planet alredy in favorites"}), 404

    # despues de todas las validaciones lo agrega
    add_fav = FavoritePlanet(user_id=user_id, planet_id=planet_id)
    db.session.add(add_fav)
    db.session.commit()

    return jsonify({"msg": "Planet added to favorites", "planet": planet.serialize()}), 201


@app.route("/favorite/planet/<int:planet_id>", methods=['DELETE'])
def delete_fav_planet(planet_id):
    data = request.get_json()
    # necesitamos el user id para saber de donde lo vamos a eliminar
    user_id = data.get("user_id")

    # validamos que exista en favoritos
    is_favorite = db.session.execute(db.select(FavoritePlanet).filter_by(
        user_id=user_id, planet_id=planet_id)).scalar_one_or_none()

    if not is_favorite:
        return jsonify({"msg": "Planet not found in favorites"}), 404

    db.session.delete(is_favorite)
    db.session.commit()

    return jsonify({"msg": "Planet deleted from favorites"}), 200


@app.route("/favorite/character/<int:character_id>", methods=['POST'])
def add_fav_character(character_id):
    data = request.get_json()
    user_id = data.get("user_id")

    user = db.session.get(User, user_id)
    character = db.session.get(Character, character_id)
    if not user or not character:
        return jsonify({"msg": "User or Character not found"}), 404
    
    add_fav= FavoriteCharacter(user_id=user_id, character_id=character_id)
    db.session.add(add_fav)
    db.session.commit()
    return jsonify({"msg":"Character added to favorites", "character":character.serialize()}), 201


@app.route("/favorite/character/<int:character_id>", methods=['DELETE'])
def delete_fav_character(character_id):
    data = request.get_json()
    user_id= data.get("user_id")

    is_favorite = db.session.execute(db.select(FavoriteCharacter).filter_by(user_id=user_id, character_id=character_id)).scalar_one_or_none()

    if not is_favorite:
        return jsonify({"msg":"Character not found in favorites"}),404
    
    db.session.delete(is_favorite)
    db.session.commit()
    return jsonify({"msg":"Character deleted from favorites"}),200


# this only runs if `$ python src/app.py` is executed
if __name__ == '__main__':
    PORT = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=PORT, debug=False)
