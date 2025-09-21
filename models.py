
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = 'users'  # 明确指定表名

    # 原有字段（保留并优化）
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 主键
    username = db.Column(db.String(10), unique=True, nullable=False)  # 用户名（8-10位，唯一）
    email = db.Column(db.String(120), unique=True, nullable=False)    # 邮箱（唯一）
    password = db.Column(db.String(256), nullable=False)              # 密码（加密存储，长度 longer for hash）
    created_at = db.Column(db.DateTime, default=db.func.now())       # 注册时间（新增，优化体验）

    # 新增字段（对应图片中所有信息）
    nickname = db.Column(db.String(50), nullable=False)               # 昵称/显示名
    birthday = db.Column(db.Date, nullable=True)                     # 生日（允许为空，可选）
    gender = db.Column(db.String(10), nullable=False)                # 性别（男/女/其他）
    location = db.Column(db.String(100), nullable=False)             # 所在地/国家
    company = db.Column(db.String(100), nullable=False)              # 公司/组织名称
    position = db.Column(db.String(50), nullable=False)              # 职位/头衔
    industry = db.Column(db.String(50), nullable=False)              # 行业领域
    company_size = db.Column(db.String(20), nullable=False)          # 公司规模

    posts = db.relationship('Post', backref='author', lazy=True, cascade='all, delete-orphan')
    images = db.relationship('Image', backref='user', lazy=True, cascade='all, delete-orphan')

    # 设置密码时自动加密
    def set_password(self, password):
        # 加密存储密码，避免明文保存
        self.password = generate_password_hash(password)

    # 添加密码验证方法（解决当前错误的关键）
    def check_password(self, password):
        # 验证输入的密码与存储的哈希值是否匹配
        return check_password_hash(self.password, password)



    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'nickname': self.nickname,
            'email': self.email,
            'gender': self.gender,
            'location': self.location,
            'company': self.company,
            'position': self.position,
            'industry': self.industry,
            'company_size': self.company_size,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class Post(db.Model):
    __tablename__ = 'posts'  # 明确指定表名

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)


class Image(db.Model):
    __tablename__ = 'images'  # 明确指定表名

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(100), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

class Carousel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    image_url = db.Column(db.String(200), nullable=False)
    title = db.Column(db.String(100))
    description = db.Column(db.String(200))
    link_url = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sort_order = db.Column(db.Integer, default=0)