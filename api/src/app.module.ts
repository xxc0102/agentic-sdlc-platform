import { Module } from "@nestjs/common";
import { ConfigModule } from "@nestjs/config";
import { JwtModule } from "@nestjs/jwt";
import { APP_GUARD } from "@nestjs/core";

import { HealthController } from "./health.controller.ts";
import { PrismaService } from "./prisma/prisma.service.ts";
import { RedisService } from "./cache/redis.service.ts";
import { BearerAuthGuard } from "./security/bearer-auth.guard.ts";
import { PermissionsGuard } from "./security/permissions.guard.ts";
import { AuthController } from "./auth/auth.controller.ts";
import { AuthService } from "./auth/auth.service.ts";
import { UploadsController } from "./auth/uploads.controller.ts";
import { ParentController } from "./parent/parent.controller.ts";
import { AccountScopeService } from "./support/account-scope.service.ts";
import { DomainEventsService } from "./support/domain-events.service.ts";
import { TasksController } from "./tasks/tasks.controller.ts";
import { TasksService } from "./tasks/tasks.service.ts";
import { ApprovalsController } from "./approvals/approvals.controller.ts";
import { ApprovalsService } from "./approvals/approvals.service.ts";
import { FeedController } from "./feed/feed.controller.ts";
import { FeedService } from "./feed/feed.service.ts";
import { LeaderboardsController } from "./leaderboards/leaderboards.controller.ts";
import { LeaderboardsService } from "./leaderboards/leaderboards.service.ts";
import { KnowledgeController } from "./knowledge/knowledge.controller.ts";
import { KnowledgeService } from "./knowledge/knowledge.service.ts";
import { RewardsController } from "./rewards/rewards.controller.ts";
import { RewardsService } from "./rewards/rewards.service.ts";
import { NotificationsController } from "./notifications/notifications.controller.ts";
import { NotificationsService } from "./notifications/notifications.service.ts";
import { AdminController } from "./admin/admin.controller.ts";
import { AdminService } from "./admin/admin.service.ts";
import { AdminWebController } from "./admin/admin-web.controller.ts";
import { AdminWebService } from "./admin/admin-web.service.ts";
import { AdminAuthController } from "./admin/admin-auth.controller.ts";
import { AdminCompatService } from "./admin/admin-compat.service.ts";
import { OutboxController } from "./outbox/outbox.controller.ts";
import { OutboxService } from "./outbox/outbox.service.ts";
import { CoffeeAdminCompatController, CoffeeController } from "./coffee/coffee.controller.ts";
import { CoffeeService } from "./coffee/coffee.service.ts";

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
    }),
    JwtModule.register({}),
  ],
  controllers: [
    HealthController,
    AuthController,
    UploadsController,
    ParentController,
    TasksController,
    ApprovalsController,
    FeedController,
    LeaderboardsController,
    KnowledgeController,
    RewardsController,
    NotificationsController,
    AdminController,
    AdminWebController,
    AdminAuthController,
    OutboxController,
    CoffeeController,
    CoffeeAdminCompatController,
  ],
  providers: [
    PrismaService,
    RedisService,
    AccountScopeService,
    DomainEventsService,
    AuthService,
    AdminCompatService,
    TasksService,
    ApprovalsService,
    FeedService,
    LeaderboardsService,
    KnowledgeService,
    RewardsService,
    NotificationsService,
    AdminService,
    AdminWebService,
    OutboxService,
    CoffeeService,
    {
      provide: APP_GUARD,
      useClass: BearerAuthGuard,
    },
    {
      provide: APP_GUARD,
      useClass: PermissionsGuard,
    },
  ],
})
export class AppModule {}
