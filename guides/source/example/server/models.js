const mongoose = require("mongoose");

const User = mongoose.model("User", new mongoose.Schema({ email: String, isAdmin: Boolean }));
const Order = mongoose.model("Order", new mongoose.Schema({ items: Array, total: Number }));
const Product = mongoose.model("Product", new mongoose.Schema({ name: String, stock: Number }));

module.exports = { User, Order, Product };
