// src/context/useRoleCheck.js
import { useAuthStore } from './authStore';

export const useRoleCheck = () => {
  const { user, isLoggedIn, isAdmin, isTailor } = useAuthStore();

  return {
    user,
    isLoggedIn,
    isAdmin,
    isTailor,
    isCustomer: () => user?.role === 'customer',
    isStaff: () => user?.role === 'staff',
    hasRole: (role) => user?.role === role,
    hasAnyRole: (roles) => roles.includes(user?.role),
    canAccess: (requiredRoles) => isLoggedIn() && requiredRoles.includes(user?.role),
  };
};
