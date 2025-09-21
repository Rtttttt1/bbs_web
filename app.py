import os
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename
from models import db, User, Post, Image, Carousel




app = Flask(__name__)
app.config['SERVER_NAME'] = 'localhost:5000'  # 或使用本地测试：'localhost:5000'
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Demons90!@localhost/bbs_forum'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 4 * 1024 * 1024  # 16MB max file size
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}  # 只允许这三种格式

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    # 获取轮播图数据
    carousels = Carousel.query.filter_by(is_active=True).order_by(Carousel.sort_order).all()
    # 获取热门帖子（按创建时间排序，取前10个）
    hot_posts = Post.query.order_by(Post.created_at.desc()).limit(10).all()

    # 获取热门图片（按上传时间排序，取前12个）
    hot_images = Image.query.order_by(Image.uploaded_at.desc()).limit(12).all()

    # 获取最新帖子（按创建时间排序，取前15个）
    latest_posts = Post.query.order_by(Post.created_at.desc()).limit(15).all()

    # 统计数据
    user_count = User.query.count()  # 所有已注册账号数量
    post_count = Post.query.count()  # 所有帖子的数量
    image_count = Image.query.count()  # 所有图片的数量

    return render_template('index.html',
                           carousels=carousels,
                           hot_posts=hot_posts,
                           hot_images=hot_images,
                           latest_posts=latest_posts,
                           user_count=user_count,  # 传递会员总数
                           post_count=post_count,  # 传递帖子总数
                           image_count=image_count)  # 传递图片总数



@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # 1. 获取所有表单字段（对应前端name属性）
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        nickname = request.form.get('nickname')
        birthday_str = request.form.get('birthday')  # 前端提交格式：YYYY-MM-DD
        gender = request.form.get('gender')
        location = request.form.get('location')
        company = request.form.get('company')
        position = request.form.get('position')
        industry = request.form.get('industry')
        company_size = request.form.get('company_size')
        agree_terms = request.form.get('agree_terms')  # 勾选则为'on'，未勾选为None

        # 2. 后端核心验证（前端验证仅防误操作，后端必须二次验证）
        errors = []
        # （1）密码一致性验证
        if password != confirm_password:
            errors.append('两次密码不一致')
        # （2）用户名长度验证
        if len(username) < 8 or len(username) > 10:
            errors.append('用户名长度需为8-10位')
        # （3）用户名/邮箱唯一性验证（避免重复注册）
        if User.query.filter_by(username=username).first():
            errors.append('用户名已存在')
        if User.query.filter_by(email=email).first():
            errors.append('邮箱已注册')
        # （4）同意条款验证
        if not agree_terms:
            errors.append('请阅读并同意服务条款和隐私政策')

        # 3. 验证不通过：返回错误信息
        if errors:
            for err in errors:
                flash(err)  # 用flash传递错误消息（前端需渲染）
            return redirect(url_for('register'))

        # 4. 验证通过：处理数据并存入数据库
        # （1）处理生日格式（字符串转date类型）
        birthday = datetime.strptime(birthday_str, '%Y-%m-%d').date() if birthday_str else None
        # （2）密码加密（永不对明文密码存储）
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')  # 安全加密算法

        # （3）创建用户对象
        new_user = User(
            username=username,
            email=email,
            password=hashed_password,
            nickname=nickname,
            birthday=birthday,
            gender=gender,
            location=location,
            company=company,
            position=position,
            industry=industry,
            company_size=company_size
        )

        # （4）提交到数据库
        try:
            db.session.add(new_user)
            db.session.commit()
            flash('注册成功！请登录')
            return redirect(url_for('login'))  # 跳转到登录页
        except Exception as e:
            db.session.rollback()  # 出错回滚
            flash(f'注册失败：{str(e)}')
            return redirect(url_for('register'))

    # 5. GET请求：返回注册页面
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        remember = True if request.form.get('remember') else False

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user, remember=remember)
            return redirect(url_for('index'))

        flash('用户名或密码错误')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/post', methods=['GET', 'POST'])
@login_required
def create_post():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']

        post = Post(title=title, content=content, author=current_user)
        db.session.add(post)
        db.session.commit()

        flash('帖子发布成功')
        return redirect(url_for('index'))

    return render_template('post.html')


@app.route('/post/<int:post_id>')
def view_post(post_id):
    post = Post.query.get_or_404(post_id)
    return render_template('view_post.html', post=post)


@app.route('/post/delete/<int:post_id>')
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)

    if post.author != current_user and not current_user.is_admin:
        abort(403)

    db.session.delete(post)
    db.session.commit()

    flash('帖子已删除')
    return redirect(url_for('index'))


@app.route('/profile/<username>')
def profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    posts = Post.query.filter_by(user_id=user.id).order_by(Post.created_at.desc()).all()
    return render_template('profile.html', user=user, posts=posts)


@app.route('/image_wall')
def image_wall():
    images = Image.query.order_by(Image.uploaded_at.desc()).all()
    return render_template('image_wall.html', images=images)


@app.route('/upload_image', methods=['GET', 'POST'])
@login_required
def upload_image():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('没有选择文件')
            return redirect(request.referrer or url_for('image_wall'))

        file = request.files['file']

        if file.filename == '':
            flash('没有选择文件')
            return redirect(request.referrer or url_for('image_wall'))

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

            image = Image(filename=filename, user=current_user)
            db.session.add(image)
            db.session.commit()

            flash('图片上传成功')
            return redirect(url_for('image_wall'))
        else:
            flash('只允许上传png、jpg、jpeg格式的图片')
            return redirect(request.referrer or url_for('image_wall'))

    # GET请求直接返回图片墙页面，因为我们使用弹窗上传
    return redirect(url_for('image_wall'))


@app.route('/image/delete/<int:image_id>')
@login_required
def delete_image(image_id):
    image = Image.query.get_or_404(image_id)

    if image.user != current_user and not current_user.is_admin:
        abort(403)

    # 删除文件
    try:
        os.remove(os.path.join(app.config['UPLOAD_FOLDER'], image.filename))
    except:
        pass

    db.session.delete(image)
    db.session.commit()

    flash('图片已删除')
    return redirect(url_for('image_wall'))


# 管理员路由
@app.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        abort(403)

    users = User.query.all()
    posts = Post.query.all()
    images = Image.query.all()

    return render_template('admin/dashboard.html', users=users, posts=posts, images=images)


@app.route('/admin/users')
@login_required
def admin_users():
    if not current_user.is_admin:
        abort(403)

    users = User.query.all()
    return render_template('admin/users.html', users=users)


@app.route('/admin/posts')
@login_required
def admin_posts():
    if not current_user.is_admin:
        abort(403)

    posts = Post.query.all()
    return render_template('admin/posts.html', posts=posts)


@app.route('/admin/user/delete/<int:user_id>')
@login_required
def admin_delete_user(user_id):
    if not current_user.is_admin:
        abort(403)

    user = User.query.get_or_404(user_id)

    # 不能删除自己
    if user.id == current_user.id:
        flash('不能删除自己的账户')
        return redirect(url_for('admin_users'))

    # 删除用户相关的帖子和图片
    Post.query.filter_by(user_id=user_id).delete()

    # 删除用户相关的图片和文件
    images = Image.query.filter_by(user_id=user_id).all()
    for image in images:
        try:
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], image.filename))
        except:
            pass
    Image.query.filter_by(user_id=user_id).delete()

    db.session.delete(user)
    db.session.commit()

    flash('用户已删除')
    return redirect(url_for('admin_users'))


@app.route('/admin/post/delete/<int:post_id>')
@login_required
def admin_delete_post(post_id):
    if not current_user.is_admin:
        abort(403)

    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()

    flash('帖子已删除')
    return redirect(url_for('admin_posts'))


# 管理员轮播图管理
@app.route('/admin/carousels')
@login_required
def admin_carousels():
    if not current_user.is_admin:
        abort(403)

    carousels = Carousel.query.order_by(Carousel.sort_order).all()
    return render_template('admin/carousels.html', carousels=carousels)


@app.route('/admin/carousel/add', methods=['GET', 'POST'])
@login_required
def admin_add_carousel():
    if not current_user.is_admin:
        abort(403)

    if request.method == 'POST':
        image_url = request.form['image_url']
        title = request.form['title']
        description = request.form['description']
        link_url = request.form['link_url']
        is_active = True if request.form.get('is_active') else False
        sort_order = int(request.form['sort_order'])

        carousel = Carousel(
            image_url=image_url,
            title=title,
            description=description,
            link_url=link_url,
            is_active=is_active,
            sort_order=sort_order
        )

        db.session.add(carousel)
        db.session.commit()

        flash('轮播图添加成功')
        return redirect(url_for('admin_carousels'))

    return render_template('admin/add_carousel.html')


@app.route('/admin/carousel/edit/<int:carousel_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_carousel(carousel_id):
    if not current_user.is_admin:
        abort(403)

    carousel = Carousel.query.get_or_404(carousel_id)

    if request.method == 'POST':
        carousel.image_url = request.form['image_url']
        carousel.title = request.form['title']
        carousel.description = request.form['description']
        carousel.link_url = request.form['link_url']
        carousel.is_active = True if request.form.get('is_active') else False
        carousel.sort_order = int(request.form['sort_order'])

        db.session.commit()

        flash('轮播图更新成功')
        return redirect(url_for('admin_carousels'))

    return render_template('admin/edit_carousel.html', carousel=carousel)


@app.route('/admin/carousel/delete/<int:carousel_id>')
@login_required
def admin_delete_carousel(carousel_id):
    if not current_user.is_admin:
        abort(403)

    carousel = Carousel.query.get_or_404(carousel_id)
    db.session.delete(carousel)
    db.session.commit()

    flash('轮播图已删除')
    return redirect(url_for('admin_carousels'))

@app.route('/some_route')
def some_view():
    # 假设需要传递当前用户或User模型
    current_user = User.query.get(1)  # 示例：获取用户实例
    return render_template('your_template.html', User=current_user)  # 传递User变量

# 在 app.py 中添加过滤器定义（可以放在路由定义之前）
@app.template_filter('number_format')
def number_format(value):
    """将数字格式化为带千位分隔符的字符串"""
    if value is None:
        return "0"
    return f"{int(value):,}"

@app.route('/terms')
def terms():  # 函数名即为端点名
    return "Terms of Service"
@app.route('/privacy-policy')
def privacy():  # 端点名默认为 'privacy'
    return "隐私政策页面"


if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        # 创建默认管理员账户（如果不存在）
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', email='admin@example.com', is_admin=True)
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()

        # 添加默认轮播图（如果不存在）
        carousels = Carousel.query.all()
        if not carousels:
            default_carousels = [
                Carousel(
                    image_url=url_for('static', filename='images/carousel1.jpg'),
                    title="欢迎来到BBS论坛",
                    description="分享你的想法和见解",
                    link_url=url_for('index'),
                    is_active=True,
                    sort_order=1
                ),
                Carousel(
                    image_url=url_for('static', filename='images/carousel2.jpg'),
                    title="精彩内容等你发现",
                    description="探索各种有趣的话题",
                    link_url=url_for('index'),
                    is_active=True,
                    sort_order=2
                ),
                Carousel(
                    image_url=url_for('static', filename='images/carousel3.jpg'),
                    title="加入我们的社区",
                    description="与志同道合的人交流",
                    link_url=url_for('register'),
                    is_active=True,
                    sort_order=3
                )
            ]

            for carousel in default_carousels:
                db.session.add(carousel)

            db.session.commit()

    app.run(debug=True)