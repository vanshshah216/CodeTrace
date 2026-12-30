import time

import pytest

from codetrace.redact import REMOVED, excerpt, redact

# Every one of these holds the word HIDEME or HIDE2ME, which must be gone afterwards. The keys are made up.
SECRETS = [
    'password = "HIDEME"',
    "const dbPassword = 'HIDEME';",
    'DB_PASS: str = "HIDEME"',
    'const secret: string = "HIDEME"',
    '{"apiKey": "HIDEME", "name": "shop"}',
    "session({ secret: 'HIDEME cat', resave: false })",
    "auth: { user: 'shop', pass: 'abcd HIDEME ijkl' }",
    'const key = process.env.JWT_SECRET || "HIDEME";',
    "const key = process.env.JWT_SECRET ?? 'HIDEME'",
    "const key = process.env.JWT_SECRET ? process.env.JWT_SECRET : 'HIDEME'",
    'KEY = os.environ.get("SECRET_KEY", "HIDEME")',
    "KEY = os.getenv('SECRET_KEY') or 'HIDEME'",
    'KEY = env("SECRET_KEY", default="HIDEME")',
    "localStorage.setItem('token', 'HIDEME')",
    'app.config["SECRET_KEY"] = "HIDEME"',
    'if (password === "HIDEME") login();',
    'if ("HIDEME" == password) {}',
    'return "HIDEME".equals(password);',
    'user.setPassword("HIDEME");',
    'private static final String SECRET = "HIDEME";',
    'secret = SecretStr("HIDEME")',
    "jwt.sign({ id: user.id }, 'HIDEME', { expiresIn: '30d' })",
    "jwt.sign(\n  { id: user.id },\n  'HIDEME',\n)",
    'jwt.decode(token, "HIDEME", algorithms=["HS256"])',
    "crypto.createHmac('sha256', 'HIDEME')",
    "app.use(cookieParser('HIDEME'))",
    'Algorithm.HMAC256("HIDEME")',
    'DriverManager.getConnection(url, "root", "HIDEME");',
    "new Sequelize('shop', 'root', 'HIDEME', { dialect: 'mysql' })",
    'server.login("me", "HIDEME")',
    "mongoose.connect('mongodb+srv://me:HIDEME@cluster0.mongodb.net/shop')",
    'url = "postgresql://me:HIDEME@localhost/shop"',
    'API_KEYS = ["a", "b", "HIDEME"]',
    'password = (\n    "abc"\n    "HIDEME"\n)',
    "const password = 'abc' + 'HIDEME'",
    'SECRET = """\nHIDEME\n"""',
    "const secret = `HIDEME`",
    'password = b"HIDEME"',
    'password = "it\\"s HIDEME"',
    "x = 'send x7Kp2QmZ9HIDEMEaB4cD8e as the key'",
    "// old one: x7Kp2QmZ9HIDEMEaB4cD8e",
    "url = 'https://api.example.com/v1?k=x7Kp2QmZ9HIDEMEaB4cD8e'",
    "x = '6xKR_EUnaoI333MuxRlv5-LwojDibdTyJYIFMHIDEMEifFwn-RfkDDgsTHF'",
    "const dbPassword = '%HIDEMEs';",
    "// password: HIDE2ME",
    "# the password is HIDE2ME",
    "PASSWORD=HIDE2ME",
    "-----BEGIN RSA PRIVATE KEY-----\nHIDEME\nHIDEME\n-----END RSA PRIVATE KEY-----",
    "-----BEGIN PRIVATE KEY-----\nHIDEME",
    "contact = 'HIDEME@example.com'",
    # known formats, joined here so that no scanner takes this file for a leak
    "x = 'AKIA" + "HIDEMEHIDEMEHIDE'",
    "// ghp_" + "HIDEMEHIDEMEHIDEMEHIDEME0123456789ab",
    "x = 'sk_live_" + "HIDEME0123456789'",
    "x = 'AIza" + "HIDEME0123456789012345678901234567'",
    "x = 'gsk_" + "HIDEME0123456789012345'",
    "x = 'eyJhbGciOiJ.eyJHIDEME.HIDEMEabc'",
    "x = 'x7Kp2QmZ9HIDEMEaB4cD8e'",
    "x = 'HIDEME/K7MDENG0bPxRfiCY1EXAMPLE2KEY+abcd3'",
]

# None of these may change: an explanation needs them.
ORDINARY = [
    "const { email, password } = req.body;",
    "const token = req.headers.authorization.split(' ')[1];",
    "const token = jwt.sign({ id }, process.env.JWT_SECRET, { expiresIn: '30d' });",
    "const decoded = jwt.verify(token, process.env.JWT_SECRET, { algorithms: ['HS256'] });",
    "password: { type: String, required: true, minlength: 6 },",
    "headers: { Authorization: `Bearer ${token}` },",
    'headers = {"Authorization": f"Bearer {token}"}',
    "if (!token) return res.status(401).json({ message: 'Not authorized' });",
    '<input type="password" name="password" placeholder="Your password" onChange={change} />',
    "user.password = await bcrypt.hash(user.password, 10);",
    "app.use('/api/auth', authRoutes);",
    "import { protect } from '../middleware/authMiddleware.js';",
    'SECRET_KEY = os.environ["SECRET_KEY"]',
    'SECRET_KEY = os.environ.get("SECRET_KEY")',
    '@Value("${jwt.secret}")',
    "const order = await Order.findById(req.params.id).populate('user', 'name');",
    'name = data.decode("utf-8")',
    "const text = uint8ArrayToBase64String(bytes);",
    "class TestOAuth2PasswordRequestFormFields2: pass",
    "const ids = await getChatFilesByChatId(id);",
    "const text = getBase64FromDataURL(url);",
    "class checkI18nPropertyFilesAreInSync {}",
    "revision = 'e2412789c190'",
    "router.route('/:id').put(protect, admin, updateProduct);",
    "import x from '@babel/plugin-proposal-class-properties/lib/index2.js'",
    "const tokens = text.split(',');",
    "fetch('https://api.example.com/v1/users?page=2')",
    'db.execute("SELECT id, name FROM users WHERE id = ?", (user_id,))',
    "router.delete('/', auth('manageUsers'), validate(schema), removeUser);",
    'def set_password(self, password):\n    """Set the password."""',
    'def make_token(user) -> str:\n    """Create a login token."""',
    'scheme = OAuth2PasswordBearer(tokenUrl="/api/token")',
    "password = PasswordField('New password', validators=[DataRequired()])",
]


@pytest.mark.parametrize("code", SECRETS)
def test_removes_secrets(code):
    clean, count = redact(code)
    assert "HIDEME" not in clean.upper().replace("HIDE2ME", "HIDEME") and REMOVED in clean and count
    assert clean.count("\n") == code.count("\n")  # so that line numbers stay right
    assert redact(clean) == (clean, 0)


@pytest.mark.parametrize("code", ORDINARY)
def test_keeps_ordinary_code(code):
    assert redact(code) == (code, 0)


@pytest.mark.parametrize("weak", ["JWT_SECRET = 'secret'", "password: 'password'", 'DB_PASSWORD = "dbpassword"', "CRON_SECRET='cron-secret'"])
def test_removes_a_weak_secret_that_repeats_its_name(weak):
    assert redact(weak)[1] == 1


@pytest.mark.parametrize("command", [
    "createdb --password %s shop", "tool --api-key=%s --fast", "subprocess.run(['tool', '--db-password', '%s'])", "curl -u anna:%s https://a.example",
    "next dev --user=anna:%s", "mysqldump -u root -p%s shop > a.sql", '"start": "run --token \'%s\'"'])
def test_removes_a_password_from_a_command(command):
    clean, count = redact(command % "hunter2x")
    assert "hunter2x" not in clean and count == 1 and clean == command % "[removed]"


@pytest.mark.parametrize("command", [
    "docker login --password-stdin", "tool --token $TOKEN", "run --password ${PASSWORD}", "tool --no-password --fast", "docker run -u 1000:1000 app",
    "mysql -u root -p shop", "ssh -p 2222 host", "for (let i = 9; i > 0; --token) go()", "mkdir -p folder/inside"])
def test_keeps_a_command_without_a_password(command):
    assert redact(command) == (command, 0)


def test_keeps_what_stands_around_a_secret():
    assert redact("connect({ user: 'root', password: 'HIDEME', name: 'shop' })")[0] == (
        f"connect({{ user: 'root', password: '{REMOVED}', name: 'shop' }})")
    assert redact("mongodb+srv://me:HIDEME@cluster0.mongodb.net/shop")[0] == f"mongodb+srv://{REMOVED}@cluster0.mongodb.net/shop"


def test_an_excerpt_knows_the_whole_file():
    source = 'a = 1\nKEY = """-----BEGIN PRIVATE KEY-----\nHIDEME\nHIDEME\n-----END PRIVATE KEY-----"""\nb = 2'
    assert excerpt(source, 3, 6).split("\n") == ["    3  ", "    4  ", '    5  """', "    6  b = 2"]
    assert excerpt(source, -5, 99).count("\n") == 5


@pytest.mark.parametrize("part", ["password=", "--password ", "-u a:", "mysql -", "mysql a -p", 'password="', "password: `", "sign(", "sign(a,", "eyJ-", "://a", "a@a.", "a" * 50, '"', "'''", "token\n",
                                  "[", "-----BEGIN ", 'get("password"', "pass is ", "1", "\\"])
def test_hostile_text_does_not_take_long(part):
    started = time.monotonic()
    redact((part * 100_000)[:100_000])
    assert time.monotonic() - started < 5
