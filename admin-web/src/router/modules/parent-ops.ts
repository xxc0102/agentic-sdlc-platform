import { AppRouteRecord } from '@/types/router'
import { parentOpsRouteAuthMap } from '@/views/parent-ops/shared/domainConfigs'

export const parentOpsRoutes: AppRouteRecord = {
  path: '/parent-ops',
  name: 'ParentOps',
  component: '/index/index',
  meta: {
    title: 'menus.parentOps.title',
    icon: 'ri:parent-line',
    roles: ['R_SUPER', 'R_ADMIN']
  },
  children: [
    {
      path: 'bindings',
      name: 'ParentOpsBindings',
      component: '/parent-ops/bindings',
      meta: {
        title: 'menus.parentOps.bindings',
        icon: 'ri:links-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap.bindings
      }
    },
    {
      path: 'school-roster',
      name: 'ParentOpsSchoolRoster',
      component: '/parent-ops/school-roster',
      meta: {
        title: 'menus.parentOps.schoolRoster',
        icon: 'ri:team-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap['school-roster']
      }
    },
    {
      path: 'seasons-tasks',
      name: 'ParentOpsSeasonsTasks',
      component: '/parent-ops/seasons-tasks',
      meta: {
        title: 'menus.parentOps.seasonsTasks',
        icon: 'ri:trophy-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap['seasons-tasks']
      }
    },
    {
      path: 'review-settlement',
      name: 'ParentOpsReviewSettlement',
      component: '/parent-ops/review-settlement',
      meta: {
        title: 'menus.parentOps.reviewSettlement',
        icon: 'ri:checkbox-multiple-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap['review-settlement']
      }
    },
    {
      path: 'class-social',
      name: 'ParentOpsClassSocial',
      component: '/parent-ops/class-social',
      meta: {
        title: 'menus.parentOps.classSocial',
        icon: 'ri:chat-4-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap['class-social']
      }
    },
    {
      path: 'rankings',
      name: 'ParentOpsRankings',
      component: '/parent-ops/rankings',
      meta: {
        title: 'menus.parentOps.rankings',
        icon: 'ri:bar-chart-grouped-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap.rankings
      }
    },
    {
      path: 'knowledge',
      name: 'ParentOpsKnowledge',
      component: '/parent-ops/knowledge',
      meta: {
        title: 'menus.parentOps.knowledge',
        icon: 'ri:book-open-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap.knowledge
      }
    },
    {
      path: 'mall-redemptions',
      name: 'ParentOpsMallRedemptions',
      component: '/parent-ops/mall-redemptions',
      meta: {
        title: 'menus.parentOps.mallRedemptions',
        icon: 'ri:gift-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap['mall-redemptions']
      }
    },
    {
      path: 'notifications',
      name: 'ParentOpsNotifications',
      component: '/parent-ops/notifications',
      meta: {
        title: 'menus.parentOps.notifications',
        icon: 'ri:notification-4-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap.notifications
      }
    },
    {
      path: 'runtime-status',
      name: 'ParentOpsRuntimeStatus',
      component: '/parent-ops/runtime-status',
      meta: {
        title: 'menus.parentOps.runtimeStatus',
        icon: 'ri:pulse-line',
        keepAlive: true,
        authList: parentOpsRouteAuthMap['runtime-status']
      }
    }
  ]
}
