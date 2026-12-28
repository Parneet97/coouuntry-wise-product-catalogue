BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TABLE categories (
    id SERIAL NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    CONSTRAINT pk_categories PRIMARY KEY (id), 
    CONSTRAINT uq_categories_name UNIQUE (name)
);

CREATE TABLE countries (
    id SERIAL NOT NULL, 
    code VARCHAR(2) NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    CONSTRAINT pk_countries PRIMARY KEY (id), 
    CONSTRAINT uq_countries_code UNIQUE (code), 
    CONSTRAINT uq_countries_name UNIQUE (name)
);

CREATE TABLE pack_sizes (
    id SERIAL NOT NULL, 
    label VARCHAR(20) NOT NULL, 
    grams INTEGER NOT NULL, 
    CONSTRAINT pk_pack_sizes PRIMARY KEY (id), 
    CONSTRAINT ck_pack_sizes_grams_positive CHECK (grams > 0), 
    CONSTRAINT uq_pack_sizes_grams UNIQUE (grams), 
    CONSTRAINT uq_pack_sizes_label UNIQUE (label)
);

CREATE TABLE subcategories (
    id SERIAL NOT NULL, 
    category_id INTEGER NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    CONSTRAINT pk_subcategories PRIMARY KEY (id), 
    CONSTRAINT fk_subcategories_category_id_categories FOREIGN KEY(category_id) REFERENCES categories (id) ON DELETE CASCADE, 
    CONSTRAINT uq_subcategories_category_name UNIQUE (category_id, name), 
    CONSTRAINT uq_subcategories_id_category UNIQUE (id, category_id)
);

CREATE TABLE users (
    id SERIAL NOT NULL, 
    email VARCHAR(255) NOT NULL, 
    full_name VARCHAR(120) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    role VARCHAR(20) NOT NULL, 
    country_id INTEGER, 
    is_active BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_users PRIMARY KEY (id), 
    CONSTRAINT ck_users_role_country CHECK ((role = 'super_admin' AND country_id IS NULL) OR (role = 'country_admin' AND country_id IS NOT NULL)), 
    CONSTRAINT ck_users_email_lower CHECK (email = lower(email)), 
    CONSTRAINT fk_users_country_id_countries FOREIGN KEY(country_id) REFERENCES countries (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_users_email UNIQUE (email), 
    CONSTRAINT ck_users_user_role CHECK (role IN ('super_admin', 'country_admin'))
);

CREATE TABLE products (
    id SERIAL NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    sku VARCHAR(40) NOT NULL, 
    description TEXT NOT NULL, 
    category_id INTEGER NOT NULL, 
    subcategory_id INTEGER, 
    status VARCHAR(20) NOT NULL, 
    deleted_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_products PRIMARY KEY (id), 
    CONSTRAINT ck_products_name_not_blank CHECK (length(trim(name)) > 0), 
    CONSTRAINT ck_products_sku_upper CHECK (sku = upper(sku)), 
    CONSTRAINT fk_products_category_id_categories FOREIGN KEY(category_id) REFERENCES categories (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_products_subcategory_in_category FOREIGN KEY(subcategory_id, category_id) REFERENCES subcategories (id, category_id) ON DELETE RESTRICT, 
    CONSTRAINT ck_products_product_status CHECK (status IN ('active', 'inactive'))
);

CREATE INDEX ix_products_category_id ON products (category_id);

CREATE INDEX ix_products_subcategory_id ON products (subcategory_id);

CREATE UNIQUE INDEX uq_products_sku_live ON products (sku) WHERE deleted_at IS NULL;

CREATE TABLE change_requests (
    id SERIAL NOT NULL, 
    product_id INTEGER NOT NULL, 
    country_id INTEGER NOT NULL, 
    type VARCHAR(20) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    note TEXT, 
    review_remark TEXT, 
    requested_by_id INTEGER NOT NULL, 
    reviewed_by_id INTEGER, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    reviewed_at TIMESTAMP WITH TIME ZONE, 
    applied_changes JSONB, 
    CONSTRAINT pk_change_requests PRIMARY KEY (id), 
    CONSTRAINT ck_change_requests_review_fields CHECK ((status = 'pending' AND reviewed_at IS NULL AND reviewed_by_id IS NULL) OR (status <> 'pending' AND reviewed_at IS NOT NULL AND reviewed_by_id IS NOT NULL)), 
    CONSTRAINT fk_change_requests_country_id_countries FOREIGN KEY(country_id) REFERENCES countries (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_change_requests_product_id_products FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_change_requests_requested_by_id_users FOREIGN KEY(requested_by_id) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_change_requests_reviewed_by_id_users FOREIGN KEY(reviewed_by_id) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT ck_change_requests_request_type CHECK (type IN ('activate', 'deactivate', 'change_pack_sizes')), 
    CONSTRAINT ck_change_requests_request_status CHECK (status IN ('pending', 'approved', 'rejected'))
);

CREATE INDEX ix_change_requests_country_status ON change_requests (country_id, status);

CREATE INDEX ix_change_requests_product_id ON change_requests (product_id);

CREATE UNIQUE INDEX uq_change_requests_one_pending ON change_requests (product_id, country_id) WHERE status = 'pending';

CREATE TABLE product_countries (
    product_id INTEGER NOT NULL, 
    country_id INTEGER NOT NULL, 
    is_available BOOLEAN NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_product_countries PRIMARY KEY (product_id, country_id), 
    CONSTRAINT fk_product_countries_country_id_countries FOREIGN KEY(country_id) REFERENCES countries (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_product_countries_product_id_products FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
);

CREATE INDEX ix_product_countries_country_id ON product_countries (country_id);

CREATE TABLE product_pack_sizes (
    product_id INTEGER NOT NULL, 
    pack_size_id INTEGER NOT NULL, 
    CONSTRAINT pk_product_pack_sizes PRIMARY KEY (product_id, pack_size_id), 
    CONSTRAINT fk_product_pack_sizes_pack_size_id_pack_sizes FOREIGN KEY(pack_size_id) REFERENCES pack_sizes (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_product_pack_sizes_product_id_products FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
);

CREATE TABLE change_request_pack_sizes (
    request_id INTEGER NOT NULL, 
    pack_size_id INTEGER NOT NULL, 
    CONSTRAINT pk_change_request_pack_sizes PRIMARY KEY (request_id, pack_size_id), 
    CONSTRAINT fk_change_request_pack_sizes_pack_size_id_pack_sizes FOREIGN KEY(pack_size_id) REFERENCES pack_sizes (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_change_request_pack_sizes_request_id_change_requests FOREIGN KEY(request_id) REFERENCES change_requests (id) ON DELETE CASCADE
);

CREATE TABLE country_pack_sizes (
    product_id INTEGER NOT NULL, 
    country_id INTEGER NOT NULL, 
    pack_size_id INTEGER NOT NULL, 
    CONSTRAINT pk_country_pack_sizes PRIMARY KEY (product_id, country_id, pack_size_id), 
    CONSTRAINT fk_country_pack_sizes_pack_size_id_pack_sizes FOREIGN KEY(pack_size_id) REFERENCES pack_sizes (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_country_pack_sizes_product_country FOREIGN KEY(product_id, country_id) REFERENCES product_countries (product_id, country_id) ON DELETE CASCADE, 
    CONSTRAINT fk_country_pack_sizes_master_pack_size FOREIGN KEY(product_id, pack_size_id) REFERENCES product_pack_sizes (product_id, pack_size_id) ON DELETE CASCADE
);

CREATE TABLE request_events (
    id SERIAL NOT NULL, 
    request_id INTEGER NOT NULL, 
    action VARCHAR(20) NOT NULL, 
    actor_id INTEGER NOT NULL, 
    remark TEXT, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_request_events PRIMARY KEY (id), 
    CONSTRAINT ck_request_events_action CHECK (action IN ('submitted', 'approved', 'rejected')), 
    CONSTRAINT fk_request_events_actor_id_users FOREIGN KEY(actor_id) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_request_events_request_id_change_requests FOREIGN KEY(request_id) REFERENCES change_requests (id) ON DELETE CASCADE
);

CREATE INDEX ix_request_events_request_id ON request_events (request_id);

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

COMMIT;

