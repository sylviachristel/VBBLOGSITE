
from flask import Flask, render_template, flash, redirect, url_for, request, session, logging

from flask_mysqldb import MySQL 
from wtforms import Form, StringField, TextAreaField, PasswordField, validators
from passlib.hash import sha256_crypt 
from functools import wraps 
# For the Flask App, all needed libraries are imported now.

# Flask App Configuration
app = Flask(__name__)
app.secret_key = 'lalaland'  # Replace with a strong secret key
app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root" 
app.config["MYSQL_PASSWORD"] = ""  
app.config["MYSQL_DB"] = "ybblog" 
app.config["MYSQL_CURSORCLASS"] = "DictCursor"

mysql = MySQL(app) 

# Needed class for the user registration form 
class RegisterForm(Form):
    name = StringField("Name Surname:", [validators.Length(min=4, max=25)])
    username = StringField("Username:", [validators.Length(min=5, max=35)])
    email = StringField("Email Address:",validators=[validators.Email(message="Please enter a valid email address.")])
    password = PasswordField("Password:", validators=[        validators.DataRequired(),
        validators.DataRequired(message="Password is required"), 
        validators.EqualTo(fieldname = "confirm", message="Passwords do not match. Please try again.")
    ])
    confirm = PasswordField("Confirm Password")

# Needed class for the login form
class LoginForm(Form):
    username = StringField("Username: ")
    password = PasswordField("Password: ")



# User Login Decorator - If the user did not login, redirect to the login page. 
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "logged_in" in session:
            # If the user is logged in, run this function
            return f(*args, **kwargs)        
        else:
            # If not, redirect to the login page
            flash("You must be logged in to access this page!", "danger")
            return redirect(url_for("login"))
    return decorated_function

# Routes

@app.route("/")
def index():
   return render_template("index.html")
@app.route("/about")
def about():
    return render_template("about.html")
@app.route("/register", methods=["GET", "POST"]) 
def register():
    form = RegisterForm(request.form)
    if request.method == "POST" and form.validate(): 
        #db registration 
        name = form.name.data
        username = form.username.data
        email = form.email.data
        password = sha256_crypt.encrypt(form.password.data) #by hashing the password it is saved to the database.
        
        # db connection
        cursor = mysql.connection.cursor() # in the configuration part mysql is used.
        
        sorgu = "INSERT INTO users(name, username, email, password) VALUES(%s, %s, %s, %s)" # id isn't added because it was set as auto increment in the database.
        
        cursor.execute(sorgu, (name, username, email, password)) 
        
        mysql.connection.commit()
        cursor.close() 
        flash("Registration is successful. You can now log in.", "success") 
        return redirect(url_for("login"))

    else:
        return render_template("register.html",form=form)
@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm(request.form)
    if request.method == "POST":
        # checking the user from the database
        username = form.username.data
        password_entered = form.password.data
        
        cursor = mysql.connection.cursor()
        sorgu = "SELECT * FROM users WHERE username = %s"
        result = cursor.execute(sorgu, (username,))
        
        if result > 0: # if the user is found
            data = cursor.fetchone() # get the user's data.
            real_password = data["password"] #veritabanından alınan şifreyi alıyoruz.
            
            # verifying the password
            if sha256_crypt.verify(password_entered, real_password): # sha256_crypt.verify() ile girilen parolanın veritabanındaki şifre ile eşleşip eşleşmediğini kontrol ediyoruz.
                flash("Logged in successfully!", "success")
                
                # if the password is correct
                session["logged_in"] = True 
                session["username"] = username
                # save the username to the session
                flash("Welcome, " + username + "!", "success")
                return redirect(url_for("index"))

            else:
                flash("Incorrect Password. Please try again.", "danger")
                return redirect(url_for("login"))
        
        else:
            flash("User not Found. Please try again.", "danger")
            return redirect(url_for("login")) 
    return render_template("login.html",form = form)

#Detail Page
@app.route("/article/<string:id>") # Dynamic URL. id parameter = article id
def article(id):
    cursor = mysql.connection.cursor()
    sorgu = "SELECT * FROM articles WHERE id = %s"
    result = cursor.execute(sorgu,(id)) 

    if result > 0:  
        article = cursor.fetchone() 
        return render_template("article.html", article=article) 
    else:
        return render_template("article.html") 



@app.route("/logout")
def logout():
    session.clear() 
    flash("You have successfully logged out!", "success")
    return redirect(url_for("index"))       

#Article Page
@app.route("/articles")
def articles():
    cursor = mysql.connection.cursor()
    sorgu = "SELECT * FROM articles"
    result = cursor.execute(sorgu)

    if result > 0: 
        return render_template("articles.html", articles=cursor.fetchall())     
    else:
        return render_template("articles.html")



@app.route("/dashboard")
@login_required 
def dashboard():
    cursor = mysql.connection.cursor()
    sorgu = "SELECT * FROM articles WHERE author = %s" 
    result = cursor.execute(sorgu, (session["username"],))
 
    if result > 0: 
        articles = cursor.fetchall() 
        return render_template("dashboard.html", articles=articles) 
    else:
        flash("You haven't added any articles yet.", "warning")
        return render_template("dashboard.html")


@app.route("/addarticle", methods=["GET", "POST"])
@login_required
def addarticle():
    form = ArticleForm(request.form)
    if request.method == "POST" and form.validate():
        title = form.title.data
        content = form.content.data
        
        cursor = mysql.connection.cursor()
        sorgu = "INSERT INTO articles(title, author, content) VALUES(%s, %s, %s)"
        cursor.execute(sorgu, (title, session["username"], content)) 
        mysql.connection.commit()
        cursor.close()

        flash("Article added successfully!", "success")
        return redirect(url_for("dashboard"))

    return render_template("addarticle.html", form=form)


# Delete Article
@app.route("/delete/<string:id>")
@login_required
def delete(id):
    cursor = mysql.connection.cursor()
    sorgu = "SELECT * FROM articles WHERE author = %s AND id = %s"
    result = cursor.execute(sorgu,(session["username"],id))

    if result > 0: 
        sorgu2 = "DELETE FROM articles WHERE id = %s"
        cursor.execute(sorgu2, (id,))
        mysql.connection.commit()
        
        flash("Article deleted successfully!.", "success")
        return redirect(url_for("dashboard"))
    
    else:
        flash("You do not have permisision to delete this article.", "danger")
        return redirect(url_for("index")) 


# Update Article
@app.route("/edit/<string:id>", methods=["GET", "POST"])
@login_required
def update(id):
    if request.method == "GET":
        cursor = mysql.connection.cursor()
        sorgu = "SELECT * FROM articles WHERE id = %s AND author = %s"
        result = cursor.execute(sorgu, (id, session["username"]))

        if result == 0:
            flash("Article not Found or Permission Denied!", "danger")
            return redirect(url_for("index"))
        else:
            article = cursor.fetchone()
            form = ArticleForm() 
            
            form.title.data = article["title"]
            form.content.data = article["content"]
            return render_template("update.html", form=form) 
    else:
        # if post request, article updating 
        form = ArticleForm(request.form)

        newTitle = form.title.data
        newContent = form.content.data

        
        sorgu2 = "UPDATE articles SET title = %s, content = %s WHERE id = %s"
        cursor = mysql.connection.cursor()
        cursor.execute(sorgu2, (newTitle, newContent, id)) 
        mysql.connection.commit()
        flash("Article updated successfully!", "success")
        return redirect(url_for("dashboard"))   




# Article Form
class ArticleForm(Form):
    title = StringField("Article Title", validators=[validators.Length(min=5, max=100)])
    content = TextAreaField("Article Content",validators=[validators.Length(min=10)]) 

# Search URL
@app.route("/search", methods=["GET", "POST"])
def search():
    if request.method == "GET": # if get request, do not show the search form
        return redirect(url_for("index"))

    else:
        keyword = request.form.get("keyword")

        cursor = mysql.connection.cursor()
        sorgu = "SELECT * FROM articles WHERE title LIKE '%" + keyword + "%' " #The LIKE operator is used in a WHERE clause to search for a specified pattern in a column.

        result = cursor.execute(sorgu) 
        if result == 0:
            flash("No articles found matching your search.", "warning")
            return redirect(url_for("articles"))

        else:
            articles = cursor.fetchall()
            return render_template("articles.html", articles=articles)



if __name__ == "__main__":
    app.run(debug=True)