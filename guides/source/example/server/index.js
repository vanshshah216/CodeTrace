const express = require("express");
const { protect } = require("./auth");
const app = express();

app.use("/api/users", require("./userRoutes"));
app.use("/api/orders", protect, require("./orderRoutes"));
app.listen(5000);
