import axios from "axios";

const api = axios.create({ baseURL: "/api" });

export const placeOrder = (items) => api.post("/orders", { items });
export const loadOrders = () => api.get("/orders");
export const loadProfile = () => api.get("/users/profile");
export const signUp = (form) => api.post("/users", form);
