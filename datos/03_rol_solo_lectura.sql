-- ============================================================================
-- Rol de solo lectura de mínimo privilegio para UniBot (unibot_lector)
-- Compatible con PostgreSQL local y servicios administrados (Supabase / Neon).
-- En producción o nube, cambie la contraseña por una clave fuerte propia.
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'unibot_lector') THEN
        CREATE ROLE unibot_lector LOGIN PASSWORD 'unibot_ro_2027';
    END IF;
EXCEPTION
    WHEN insufficient_privilege THEN
        RAISE NOTICE 'Sin privilegios para CREATE ROLE en este servicio administrado; cree el usuario lector desde el panel del proveedor o use permisos de solo lectura por sesión.';
END
$$;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'unibot_lector') THEN
        REVOKE ALL ON SCHEMA public FROM unibot_lector;
        GRANT USAGE ON SCHEMA dw TO unibot_lector;
        GRANT SELECT ON ALL TABLES IN SCHEMA dw TO unibot_lector;
        ALTER DEFAULT PRIVILEGES IN SCHEMA dw GRANT SELECT ON TABLES TO unibot_lector;
    END IF;
EXCEPTION
    WHEN insufficient_privilege THEN
        RAISE NOTICE 'Permisos GRANT/REVOKE aplicados parcialmente según restricciones del servicio.';
END
$$;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'unibot_lector') THEN
        ALTER ROLE unibot_lector SET default_transaction_read_only = on;
        ALTER ROLE unibot_lector SET statement_timeout = '3000ms';
        ALTER ROLE unibot_lector SET search_path = dw;
    END IF;
EXCEPTION
    WHEN insufficient_privilege THEN
        RAISE NOTICE 'ALTER ROLE omitido por restricciones del proveedor; el agente igual fuerza READ ONLY y statement_timeout en cada sesión.';
END
$$;
