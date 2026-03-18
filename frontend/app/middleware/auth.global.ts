// middleware/auth.ts
export default defineNuxtRouteMiddleware((to) => {
  // Durante SSR, o cookie já está disponível via useCookie no useApi/useAuth.
  // Mas se por algum motivo o estado ainda não hidratou, deixa o client resolver.
  if (import.meta.server) return

  const { isAuthenticated, user, getDashboardRoute } = useAuth()

  if (to.path === '/login') {
    if (isAuthenticated.value && user.value) {
      if (user.value.mustChangePassword) return navigateTo('/trocar-senha')
      return navigateTo(getDashboardRoute(user.value.role))
    }
    return
  }

  if (to.path === '/') {
    if (!isAuthenticated.value) return navigateTo('/login')
    if (user.value) return navigateTo(getDashboardRoute(user.value.role))
  }

  if (!isAuthenticated.value) return navigateTo('/login')

  // Força troca de senha antes de qualquer outra rota do dashboard
  if (user.value?.mustChangePassword && to.path !== '/trocar-senha') {
    return navigateTo('/trocar-senha')
  }

  // Usuário sem necessidade de trocar senha não acessa /trocar-senha diretamente
  if (!user.value?.mustChangePassword && to.path === '/trocar-senha') {
    return navigateTo(getDashboardRoute(user.value!.role))
  }

  const roleGuards: Record<string, string[]> = {
    '/dashboard/root':        ['root'],
    '/dashboard/coordenador': ['coordenador', 'root'],
    '/dashboard/professor':   ['professor', 'root'],
  }

  const requiredRoles = Object.entries(roleGuards).find(([path]) =>
    to.path.startsWith(path)
  )?.[1]

  if (requiredRoles && user.value && !requiredRoles.includes(user.value.role)) {
    return navigateTo(getDashboardRoute(user.value.role))
  }
})