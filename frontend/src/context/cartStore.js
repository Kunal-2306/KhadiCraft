// src/context/cartStore.js
import { create } from 'zustand';
import toast from 'react-hot-toast';

export const useCartStore = create((set, get) => ({
  items: JSON.parse(localStorage.getItem('kc_cart') || '[]'),

  _save: (items) => {
    localStorage.setItem('kc_cart', JSON.stringify(items));
    set({ items });
  },

  addItem: (product, quantity = 1, variant = null) => {
    const items = get().items;
    const key   = `${product.id}-${variant?.id || 'default'}`;
    const idx   = items.findIndex(i => i.key === key);

    if (idx >= 0) {
      const updated = [...items];
      updated[idx] = { ...updated[idx], quantity: updated[idx].quantity + quantity };
      get()._save(updated);
    } else {
      get()._save([...items, {
        key,
        product,
        variant,
        quantity,
        price: variant?.price || product.sale_price || product.price,
      }]);
    }
    toast.success(`${product.name} added to cart!`);
  },

  removeItem: (key) => {
    get()._save(get().items.filter(i => i.key !== key));
  },

  updateQty: (key, qty) => {
    if (qty <= 0) { get().removeItem(key); return; }
    get()._save(get().items.map(i => i.key === key ? { ...i, quantity: qty } : i));
  },

  clearCart: () => {
    localStorage.removeItem('kc_cart');
    set({ items: [] });
  },

  total:    () => get().items.reduce((s, i) => s + (i.price * i.quantity), 0),
  count:    () => get().items.reduce((s, i) => s + i.quantity, 0),
  subtotal: () => get().items.reduce((s, i) => s + (i.price * i.quantity), 0),
}));
