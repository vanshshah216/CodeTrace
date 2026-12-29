const router = require("express").Router();
const { protect, admin } = require("./auth");
const { signUp, profile, getUser, removeUser } = require("./userController");

router.post("/", signUp);
router.get("/profile", protect, profile);
router.get("/:id", protect, admin, getUser);
router.delete("/:id", protect, admin, removeUser);

module.exports = router;
