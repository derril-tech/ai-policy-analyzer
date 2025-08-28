-- Migration: Rollback user authentication and authorization tables
-- Version: 005
-- Description: Remove organizations, users, workspaces, and membership tables

-- Remove default data
DELETE FROM workspace_memberships WHERE workspace_id IN (
    SELECT id FROM workspaces WHERE name = 'Default Workspace'
);
DELETE FROM workspaces WHERE name = 'Default Workspace';
DELETE FROM organizations WHERE name = 'Default Organization';

-- Drop indexes
DROP INDEX IF EXISTS idx_workspace_memberships_workspace;
DROP INDEX IF EXISTS idx_workspace_memberships_user;
DROP INDEX IF EXISTS idx_workspaces_organization;
DROP INDEX IF EXISTS idx_users_organization;
DROP INDEX IF EXISTS idx_users_email;

-- Drop tables (in reverse order due to foreign keys)
DROP TABLE IF EXISTS workspace_memberships;
DROP TABLE IF EXISTS workspaces;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS organizations;
