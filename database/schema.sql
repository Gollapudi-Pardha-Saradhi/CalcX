-- =====================================================================
-- CalcX - MySQL schema (MySQL 8.0.16+)
-- Run: mysql -u root -p < database/schema.sql
-- Safe to re-run: uses IF NOT EXISTS and does not delete existing data.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS calcx_calculator
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE calcx_calculator;

-- Every successful calculation --------------------------------------

CREATE TABLE IF NOT EXISTS calculation_history (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    expression  TEXT         NOT NULL,
    result      TEXT         NOT NULL,
    angle_mode  VARCHAR(3)   NOT NULL DEFAULT 'DEG',
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    CONSTRAINT chk_history_angle_mode
        CHECK (angle_mode IN ('DEG', 'RAD')),

    INDEX idx_history_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- AI explanations linked to a calculation ----------------------------

CREATE TABLE IF NOT EXISTS ai_explanations (
    id               INT UNSIGNED NOT NULL AUTO_INCREMENT,
    calculation_id   INT UNSIGNED NOT NULL,
    explanation      LONGTEXT     NOT NULL,
    explanation_type VARCHAR(50)  NOT NULL,
    created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    INDEX idx_explanations_calculation (calculation_id),

    CONSTRAINT fk_explanations_calculation
        FOREIGN KEY (calculation_id)
        REFERENCES calculation_history (id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- Application settings -----------------------------------------------

CREATE TABLE IF NOT EXISTS user_settings (
    id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
    setting_name  VARCHAR(100) NOT NULL,
    setting_value TEXT,
    updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                               ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    UNIQUE KEY uq_setting_name (setting_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- AI Assistant conversations -----------------------------------------

CREATE TABLE IF NOT EXISTS ai_conversations (
    id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
    title      VARCHAR(200) NOT NULL DEFAULT 'New Chat',
    created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    INDEX idx_conversations_updated (updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- Messages belonging to each conversation ----------------------------

CREATE TABLE IF NOT EXISTS ai_messages (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    conversation_id INT UNSIGNED NOT NULL,
    role            ENUM('user', 'assistant') NOT NULL,
    content         LONGTEXT NOT NULL,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    INDEX idx_messages_conversation (conversation_id, id),

    CONSTRAINT fk_ai_messages_conversation
        FOREIGN KEY (conversation_id)
        REFERENCES ai_conversations(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;