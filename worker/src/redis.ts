import Redis from "ioredis";

let client: Redis | null = null;

export function getRedis() {
  if (!process.env.REDIS_URL) {
    return null;
  }
  if (!client) {
    client = new Redis(process.env.REDIS_URL, {
      lazyConnect: true,
      maxRetriesPerRequest: 1,
    });
  }
  return client;
}

export async function deleteByPattern(pattern: string) {
  const connection = getRedis();
  if (!connection) {
    return 0;
  }
  if (connection.status === "wait") {
    await connection.connect();
  }

  let cursor = "0";
  let deleted = 0;
  do {
    const [nextCursor, keys] = await connection.scan(cursor, "MATCH", pattern, "COUNT", 200);
    cursor = nextCursor;
    if (keys.length) {
      deleted += await connection.del(...keys);
    }
  } while (cursor !== "0");

  return deleted;
}
