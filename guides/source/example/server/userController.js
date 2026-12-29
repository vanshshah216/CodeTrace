const { User } = require("./models");

const publicUser = (user) => ({ id: user.id, email: user.email });

const signUp = async (req, res) => {
  const user = await User.create(req.body);
  res.status(201).json(publicUser(user));
};

const profile = async (req, res) => {
  res.json(publicUser(await User.findById(req.user.id)));
};

const getUser = async (req, res) => {
  res.json(publicUser(await User.findById(req.params.id)));
};

const removeUser = async (req, res) => {
  await User.findByIdAndDelete(req.params.id);
  res.status(204).end();
};

module.exports = { signUp, profile, getUser, removeUser };
