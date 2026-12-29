const { Product } = require("./models");

const takeStock = async (items) => {
  for (const item of items) {
    await Product.updateOne({ _id: item.id }, { $inc: { stock: -item.count } });
  }
};

module.exports = { takeStock };
