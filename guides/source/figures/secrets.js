mongoose.connect("mongodb://admin:Winter2026!@db.example.com/shop");
const JWT_SECRET = process.env.JWT_SECRET || "my-shop-secret-42";
const token = jwt.sign({ id: user.id }, "another one", { expiresIn: "7d" });
// ask priya.k@example.com for the new password: hunter2-Blue
app.get("/api/token", readToken);
