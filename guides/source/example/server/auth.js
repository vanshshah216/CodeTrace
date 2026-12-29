const jwt = require("jsonwebtoken");
const { User } = require("./models");

const protect = async (req, res, next) => {
  const token = jwt.verify(req.headers.authorization, process.env.SECRET);
  req.user = await User.findById(token.id);
  next();
};

const admin = (req, res, next) => {
  if (!req.user.isAdmin) return res.status(403).end();
  next();
};

module.exports = { protect, admin };
