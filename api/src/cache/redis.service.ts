import { Injectable, Logger, OnModuleDestroy } from "@nestjs/common";
import Redis from "ioredis";

@Injectable()
export class RedisService implements OnModuleDestroy {
  private readonly logger = new Logger(RedisService.name);
  private client: Redis | null = null;

  private getClient() {
    const url = process.env.REDIS_URL;
    if (!url) {
      return null;
    }
    if (!this.client) {
      this.client = new Redis(url, {
        lazyConnect: true,
        maxRetriesPerRequest: 1,
      });
    }
    return this.client;
  }

  async getJson<T>(key: string): Promise<T | null> {
    const client = this.getClient();
    if (!client) {
      return null;
    }
    try {
      if (client.status === "wait") {
        await client.connect();
      }
      const value = await client.get(key);
      return value ? (JSON.parse(value) as T) : null;
    } catch (error) {
      this.logger.warn(`redis getJson failed for ${key}: ${String(error)}`);
      return null;
    }
  }

  async getString(key: string): Promise<string | null> {
    const client = this.getClient();
    if (!client) {
      return null;
    }
    try {
      if (client.status === "wait") {
        await client.connect();
      }
      return await client.get(key);
    } catch (error) {
      this.logger.warn(`redis getString failed for ${key}: ${String(error)}`);
      return null;
    }
  }

  async setJson(key: string, value: unknown, ttlSeconds: number) {
    const client = this.getClient();
    if (!client) {
      return;
    }
    try {
      if (client.status === "wait") {
        await client.connect();
      }
      await client.set(key, JSON.stringify(value), "EX", ttlSeconds);
    } catch (error) {
      this.logger.warn(`redis setJson failed for ${key}: ${String(error)}`);
    }
  }

  async setString(key: string, value: string, ttlSeconds: number) {
    const client = this.getClient();
    if (!client) {
      return;
    }
    try {
      if (client.status === "wait") {
        await client.connect();
      }
      await client.set(key, value, "EX", ttlSeconds);
    } catch (error) {
      this.logger.warn(`redis setString failed for ${key}: ${String(error)}`);
    }
  }

  async delete(key: string) {
    const client = this.getClient();
    if (!client) {
      return;
    }
    try {
      if (client.status === "wait") {
        await client.connect();
      }
      await client.del(key);
    } catch (error) {
      this.logger.warn(`redis delete failed for ${key}: ${String(error)}`);
    }
  }

  async deletePattern(pattern: string) {
    const client = this.getClient();
    if (!client) {
      return;
    }
    try {
      if (client.status === "wait") {
        await client.connect();
      }

      let cursor = "0";
      do {
        const [nextCursor, keys] = await client.scan(cursor, "MATCH", pattern, "COUNT", 200);
        cursor = nextCursor;
        if (keys.length) {
          await client.del(...keys);
        }
      } while (cursor !== "0");
    } catch (error) {
      this.logger.warn(`redis deletePattern failed for ${pattern}: ${String(error)}`);
    }
  }

  async onModuleDestroy() {
    if (this.client) {
      await this.client.quit();
    }
  }
}
