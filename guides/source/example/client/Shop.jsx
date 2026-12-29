import { placeOrder, loadOrders, loadProfile, signUp } from "./api";

export function Cart({ items }) {
  const buy = async () => {
    await placeOrder(items);
  };
  return <button onClick={buy}>Buy now</button>;
}

export function Orders() {
  const refresh = () => loadOrders();
  return <button onClick={refresh}>Refresh</button>;
}

export function Account() {
  const show = () => loadProfile();
  const join = () => signUp({ email: "a@b.c" });
  return (
    <div>
      <button onClick={show}>My profile</button>
      <button onClick={join}>Sign up</button>
    </div>
  );
}
