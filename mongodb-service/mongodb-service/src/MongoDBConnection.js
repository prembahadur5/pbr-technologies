
import { DurableObject } from "cloudflare:workers";
import { MongoClient } from "mongodb";

const ALLOWED_COLLECTIONS = new Set([
  "portfolio",
  "team",
  "blog",
  "leads",
  "job_applications"
]);

const WRITABLE_COLLECTIONS = new Set([
  "leads",
  "job_applications"
]);

function validateCollection(name) {
  if (!ALLOWED_COLLECTIONS.has(name)) {
    throw new Error("Collection not permitted");
  }
}

function validateFilter(filter) {
  if (!filter || typeof filter !== "object" || Array.isArray(filter)) {
    throw new Error("Invalid database filter");
  }

  const allowedFields = new Set([
    "published",
    "slug"
  ]);

  for (const [key, value] of Object.entries(filter)) {
    if (!allowedFields.has(key)) {
      throw new Error("Filter field not permitted");
    }

    if (
      key === "published" &&
      value &&
      typeof value === "object"
    ) {
      if (
        Object.keys(value).length !== 1 ||
        value.$ne !== false
      ) {
        throw new Error("Invalid published filter");
      }
    } else if (
      typeof value !== "string" &&
      typeof value !== "boolean"
    ) {
      throw new Error("Invalid filter value");
    }
  }
}

export class MongoDBConnection extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);

    this.client = new MongoClient(env.MONGODB_URI, {
      maxPoolSize: 1,
      minPoolSize: 0,
      serverSelectionTimeoutMS: 5000,
      maxIdleTimeMS: 20000
    });
  }

  async getCollection(name) {
    validateCollection(name);

    if (!this.env.MONGODB_URI) {
      throw new Error("MongoDB connection is not configured");
    }

    await this.client.connect();

    return this.client
      .db(this.env.DB_NAME || "pbr_technologies")
      .collection(name);
  }

  async list(name, filter = {}, limit = 100) {
    validateFilter(filter);

    if (!Number.isInteger(limit) || limit < 1 || limit > 100) {
      throw new Error("Invalid result limit");
    }

    const collection = await this.getCollection(name);

    return await collection
      .find(filter, { projection: { _id: 0 } })
      .sort({ created_at: -1 })
      .limit(limit)
      .toArray();
  }

  async findOne(name, filter = {}) {
    validateFilter(filter);

    const collection = await this.getCollection(name);

    return await collection.findOne(
      filter,
      { projection: { _id: 0 } }
    );
  }

  async insertOne(name, document) {
    if (!WRITABLE_COLLECTIONS.has(name)) {
      throw new Error("Insert not permitted for this collection");
    }

    if (
      !document ||
      typeof document !== "object" ||
      Array.isArray(document)
    ) {
      throw new Error("Invalid document");
    }

    const collection = await this.getCollection(name);
    const result = await collection.insertOne(document);

    return {
      acknowledged: result.acknowledged,
      insertedId: result.insertedId.toString()
    };
  }

  async count(name) {
    validateCollection(name);

    const collection = await this.getCollection(name);

    return await collection.countDocuments({});
  }
}
