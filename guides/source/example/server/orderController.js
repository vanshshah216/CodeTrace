const { Order } = require("./models");
const { takeStock } = require("./stock");

const listOrders = async (req, res) => {
  res.json(await Order.find({ user: req.user.id }));
};

const createOrder = async (req, res) => {
  const items = req.body.items;
  if (!items || items.length === 0) {
    return res.status(400).json({ message: "The cart is empty" });
  }
  await takeStock(items);
  const order = await Order.create({ user: req.user.id, items });
  res.status(201).json(order);
};

module.exports = { listOrders, createOrder };
