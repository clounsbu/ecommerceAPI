
from asyncio.windows_events import NULL

from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import Float, ForeignKey, Table, Column, String, Integer, select
from marshmallow import ValidationError
from typing import List, Optional

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+mysqlconnector://root:Greyghost514@localhost/ecommerce_api'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS']=False

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)
db.init_app(app)
ma = Marshmallow(app)

# define models
# user model with id, name, address, email
class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    address: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

# order model with id, order_date, user_id foreign key to users table
class Order(Base):
    __tablename__ = 'orders'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_date: Mapped[str] = mapped_column(String(20), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id'), nullable=False)
    user: Mapped[User] = relationship('User', backref='orders')

#  product model with id, product_name, price
class Product(Base):
    __tablename__ = 'products'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_name: Mapped[str] = mapped_column(String(100), nullable=False)
    # price float
    price: Mapped[Float] = mapped_column(Float, nullable=False)

# Order product association table
order_product = Table('order_product', Base.metadata,   
    Column('order_id', Integer, ForeignKey('orders.id'), primary_key=True),
    Column('product_id', Integer, ForeignKey('products.id'), primary_key=True)
)

# create marshmallow schemas
class UserSchema(ma.SQLAlchemySchema):
    class Meta:
        model = User
    id = ma.auto_field(dump_only=True)
    name = ma.auto_field()
    address = ma.auto_field()
    email = ma.auto_field()

# order schema with user field that is a nested user schema
class OrderSchema(ma.SQLAlchemySchema):
    class Meta:
        model = Order
    id = ma.auto_field(dump_only=True)
    order_date = ma.auto_field()
    user_id = ma.auto_field()
    user = ma.auto_field(dump_only=True)

# product schema with id, product_name, price
class ProductSchema(ma.SQLAlchemySchema):
    class Meta:
        model = Product
    id = ma.auto_field(dump_only=True)
    product_name = ma.auto_field()
    price = ma.auto_field()
     
# product schema
user_schema = UserSchema()
users_schema = UserSchema(many=True)
order_schema = OrderSchema()
orders_schema = OrderSchema(many=True)
product_schema = ProductSchema()
products_schema = ProductSchema(many=True)



# routes for users
@app.route('/users', methods=['POST'])
def create_user():
    try:
        user_data = user_schema.load(request.json)
    except ValidationError as err:
        return jsonify(err.messages), 400
    
# create new user object and add to database
    new_user = User(name=user_data['name'], address=user_data['address'], email=user_data['email'])
    db.session.add(new_user)
    db.session.commit()

    return user_schema.jsonify(new_user), 201


# read individual user
@app.route('/users/<int:id>', methods=['GET'])
def get_user(id):
    user = db.session.get(User, id)
    return user_schema.jsonify(user), 200

# read users
@app.route('/users', methods=['GET'])
def get_users():
    query = select(User)
    users = db.session.execute(query).scalars().all()
    return users_schema.jsonify(users), 200

# update individual user
@app.route('/users/<int:id>', methods=['PUT'])
def update_user(id):
    user = db.session.get(User, id)

    if not user:
        return jsonify({"message": "Invalid user id"}), 400
    
    try: 
        user_data = user_schema.load(request.json)

    except ValidationError as e:
        return jsonify(e.messages), 400
    user.name = user_data['name']
    user.address = user_data['address']
    user.email = user_data['email']


    db.session.commit()
    return user_schema.jsonify(user), 200

# DELETE a User
@app.route('/users/<int:id>', methods=['DELETE'])
def delete_user(id):
    user = db.session.get(User, id)

    if not user:
        return jsonify({"message": "Invalid user id"}), 400
    
    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": f"Successfully deleted user {id}"}), 200

# routes for products
@app.route('/products', methods=['POST'])
def create_product():
    product_data = request.json
    new_product = Product(product_name=product_data['product_name'], price=product_data['price'])
    db.session.add(new_product)
    db.session.commit()
    return jsonify({"message": f"Successfully created product {new_product.product_name} with id {new_product.id}"}), 201

# read individual product by id
@app.route('/products/<int:id>', methods=["GET"])
def get_product(id):
    product = db.session.get(Product, id)
    return user_schema.jsonify(product), 200

# read products
@app.route('/products', methods=['GET'])
def get_products():
    query = select(Product)
    products = db.session.execute(query).scalars().all()
    return user_schema.jsonify(products), 200

# Update a product by id
@app.route('/products/<int:id>', methods=['PUT'])
def update_product(id):
    product = db.session.get(Product, id)

    if not product:
        return jsonify({"message": "Invalid user id"}), 400
    
    try:
        product_data = request.json
        product.product_name = product_data['product_name']
        product.price = product_data['price']
    except ValidationError as e:
        return jsonify(e.messages), 400
    db.session.commit()
    return jsonify({"message": f"Successfully updated product {product.product_name} with id {product.id}"}), 200

# DELETE a product by id
@app.route('/products/<int:id>', methods=['DELETE'])    
def delete_product(id):
    product = db.session.get(Product, id)

    if not product:
        return jsonify({"message": "Invalid user id"}), 400
    
    db.session.delete(product)
    db.session.commit()
    return jsonify({"message": f"Successfully deleted product {id}"}), 200


# routes for orders
@app.route('/orders', methods=['POST']) 
# create new order with order date and user id, return error if user id is invalid
def create_order():
    try:
        order_data = order_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400
    new_order = Order(order_date=order_data['order_date'], user_id=order_data['user_id'])
    db.session.add(new_order)
    db.session.commit()
    return order_schema.jsonify(new_order), 201

# add a product to an order by order id and product id
@app.route('/orders/<int:order_id>/products/<int:product_id>', methods=['POST'])
def add_product_to_order(order_id, product_id):
    order = db.session.get(Order, order_id)
    product = db.session.get(Product, product_id)

    if not order or not product:
        return jsonify({"message": "Invalid order id or product id"}), 400
    
    stmt = order_product.insert().values(order_id=order_id, product_id=product_id)
    db.session.execute(stmt)
    db.session.commit()
    return jsonify({"message": f"Successfully added product {product.product_name} to order {order.id}"}), 200

# get all orders for a user by user id
@app.route('/users/<int:user_id>/orders', methods=['GET'])
def get_orders_for_user(user_id):
    user = db.session.get(User, user_id)

    if not user:
        return jsonify({"message": "Invalid user id"}), 400
    
    orders = user.orders
    return orders_schema.jsonify(orders), 200


# get all products for an order by order id
@app.route('/orders/<int:order_id>/products', methods=['GET'])  
def get_products_for_order(order_id):
    order = db.session.get(Order, order_id)

    if not order:
        return jsonify({"message": "Invalid order id"}), 400
    
    stmt = select(Product).join(order_product).where(order_product.c.order_id == order_id)
    products = db.session.execute(stmt).scalars().all()
    return product_schema.jsonify(products), 200

# delete an order by id
@app.route('/orders/<int:id>', methods=['DELETE'])  
def delete_order(id):
    order = db.session.get(Order, id)

    if not order:
        return jsonify({"message": "Invalid order id"}), 400
    
    db.session.delete(order)
    db.session.commit()
    return jsonify({"message": f"Successfully deleted order {id}"}), 200



if __name__ == '__main__':
    with app.app_context():
        db.create_all() 
        app.run(debug=True) 