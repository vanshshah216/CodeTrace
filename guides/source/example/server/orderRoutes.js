const router = require("express").Router();
const { listOrders, createOrder } = require("./orderController");

router.get("/", listOrders);
router.post("/", createOrder);

module.exports = router;
