CREATE TABLE IF NOT EXISTS houses (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS devices (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS readings (
    id BIGSERIAL PRIMARY KEY,
    telegram_user_id BIGINT NOT NULL,
    house_id BIGINT NOT NULL REFERENCES houses (id),
    device_id BIGINT NOT NULL REFERENCES devices (id),
    supply NUMERIC(12, 3) NOT NULL,
    return_value NUMERIC(12, 3) NOT NULL,
    flow NUMERIC(12, 3) NOT NULL,
    operating_time NUMERIC(12, 3) NOT NULL,
    energy NUMERIC(12, 3) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
