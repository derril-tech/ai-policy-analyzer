-- Row Level Security (RLS) Policies for AI Policy Analyzer

-- Enable RLS on all relevant tables
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspace_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE regulations ENABLE ROW LEVEL SECURITY;
ALTER TABLE clauses ENABLE ROW LEVEL SECURITY;
ALTER TABLE comparisons ENABLE ROW LEVEL SECURITY;
ALTER TABLE impacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE updates ENABLE ROW LEVEL SECURITY;
ALTER TABLE qa_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE answers ENABLE ROW LEVEL SECURITY;
ALTER TABLE citations ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;

-- Create a function to get current user ID from context
CREATE OR REPLACE FUNCTION current_user_id()
RETURNS UUID
LANGUAGE sql
STABLE
AS $$
    SELECT nullif(current_setting('app.current_user_id', true), '')::uuid;
$$;

-- Create a function to get current user's organization ID
CREATE OR REPLACE FUNCTION current_user_organization_id()
RETURNS UUID
LANGUAGE sql
STABLE
AS $$
    SELECT organization_id
    FROM users
    WHERE id = current_user_id();
$$;

-- Organizations table policies
CREATE POLICY organizations_policy ON organizations
    FOR ALL USING (
        id = current_user_organization_id() OR
        current_user_id() IS NULL  -- Allow for system operations
    );

-- Users table policies
CREATE POLICY users_own_data ON users
    FOR ALL USING (id = current_user_id());

CREATE POLICY users_same_org ON users
    FOR SELECT USING (
        organization_id = current_user_organization_id()
    );

-- Workspaces table policies
CREATE POLICY workspace_members ON workspaces
    FOR ALL USING (
        id IN (
            SELECT workspace_id
            FROM workspace_memberships
            WHERE user_id = current_user_id()
        ) OR
        organization_id = current_user_organization_id()
    );

-- Workspace memberships policies
CREATE POLICY workspace_membership_access ON workspace_memberships
    FOR ALL USING (
        user_id = current_user_id() OR
        workspace_id IN (
            SELECT workspace_id
            FROM workspace_memberships
            WHERE user_id = current_user_id()
        )
    );

-- Regulations table policies
CREATE POLICY regulation_workspace_access ON regulations
    FOR ALL USING (
        workspace_id IN (
            SELECT workspace_id
            FROM workspace_memberships
            WHERE user_id = current_user_id()
        )
    );

-- Clauses table policies (inherits from regulations)
CREATE POLICY clause_workspace_access ON clauses
    FOR ALL USING (
        regulation_id IN (
            SELECT r.id
            FROM regulations r
            JOIN workspace_memberships wm ON r.workspace_id = wm.workspace_id
            WHERE wm.user_id = current_user_id()
        )
    );

-- Comparisons table policies
CREATE POLICY comparison_workspace_access ON comparisons
    FOR ALL USING (
        workspace_id IN (
            SELECT workspace_id
            FROM workspace_memberships
            WHERE user_id = current_user_id()
        )
    );

-- QA Sessions table policies
CREATE POLICY qa_session_workspace_access ON qa_sessions
    FOR ALL USING (
        workspace_id IN (
            SELECT workspace_id
            FROM workspace_memberships
            WHERE user_id = current_user_id()
        )
    );

-- Answers table policies (inherits from qa_sessions)
CREATE POLICY answer_workspace_access ON answers
    FOR ALL USING (
        qa_session_id IN (
            SELECT qs.id
            FROM qa_sessions qs
            JOIN workspace_memberships wm ON qs.workspace_id = wm.workspace_id
            WHERE wm.user_id = current_user_id()
        )
    );

-- Citations table policies (inherits from answers)
CREATE POLICY citation_workspace_access ON citations
    FOR ALL USING (
        answer_id IN (
            SELECT a.id
            FROM answers a
            JOIN qa_sessions qs ON a.qa_session_id = qs.id
            JOIN workspace_memberships wm ON qs.workspace_id = wm.workspace_id
            WHERE wm.user_id = current_user_id()
        )
    );

-- Reports table policies
CREATE POLICY report_workspace_access ON reports
    FOR ALL USING (
        workspace_id IN (
            SELECT workspace_id
            FROM workspace_memberships
            WHERE user_id = current_user_id()
        )
    );

-- Audit log policies (users can only see their own actions and actions in their workspaces)
CREATE POLICY audit_log_access ON audit_log
    FOR SELECT USING (
        user_id = current_user_id() OR
        workspace_id IN (
            SELECT workspace_id
            FROM workspace_memberships
            WHERE user_id = current_user_id()
        )
    );

-- Allow system-level operations (for workers and background tasks)
-- These policies allow operations when no user context is set
CREATE POLICY system_operations ON organizations FOR SELECT USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON users FOR SELECT USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON workspaces FOR SELECT USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON workspace_memberships FOR SELECT USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON regulations FOR ALL USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON clauses FOR ALL USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON comparisons FOR ALL USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON qa_sessions FOR ALL USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON answers FOR ALL USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON citations FOR ALL USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON reports FOR ALL USING (current_user_id() IS NULL);
CREATE POLICY system_operations ON audit_log FOR INSERT USING (current_user_id() IS NULL);

-- Function to set user context for RLS
CREATE OR REPLACE FUNCTION set_user_context(user_uuid UUID)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    -- Validate that the user exists
    IF NOT EXISTS (SELECT 1 FROM users WHERE id = user_uuid) THEN
        RAISE EXCEPTION 'User does not exist';
    END IF;

    -- Set the user context
    PERFORM set_config('app.current_user_id', user_uuid::text, false);

    -- Log the context setting (for audit purposes)
    INSERT INTO audit_log (user_id, action, resource_type, resource_id, details)
    VALUES (user_uuid, 'context_set', 'user', user_uuid, jsonb_build_object('timestamp', now()));
END;
$$;

-- Function to clear user context
CREATE OR REPLACE FUNCTION clear_user_context()
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    current_user UUID;
BEGIN
    -- Get current user before clearing
    current_user := current_user_id();

    -- Clear the user context
    PERFORM set_config('app.current_user_id', '', false);

    -- Log the context clearing (for audit purposes)
    IF current_user IS NOT NULL THEN
        INSERT INTO audit_log (user_id, action, resource_type, details)
        VALUES (current_user, 'context_cleared', 'user', jsonb_build_object('timestamp', now()));
    END IF;
END;
$$;

-- Function to check if user has access to a workspace
CREATE OR REPLACE FUNCTION user_has_workspace_access(user_uuid UUID, workspace_uuid UUID)
RETURNS boolean
LANGUAGE sql
SECURITY DEFINER
STABLE
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM workspace_memberships
        WHERE user_id = user_uuid AND workspace_id = workspace_uuid
    );
$$;

-- Function to get user's role in a workspace
CREATE OR REPLACE FUNCTION get_user_workspace_role(user_uuid UUID, workspace_uuid UUID)
RETURNS text
LANGUAGE sql
SECURITY DEFINER
STABLE
AS $$
    SELECT COALESCE(
        (SELECT role FROM workspace_memberships
         WHERE user_id = user_uuid AND workspace_id = workspace_uuid),
        'none'
    );
$$;

-- Function to validate workspace access (for use in application code)
CREATE OR REPLACE FUNCTION validate_workspace_access(user_uuid UUID, workspace_uuid UUID)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    IF NOT user_has_workspace_access(user_uuid, workspace_uuid) THEN
        RAISE EXCEPTION 'Access denied: User % does not have access to workspace %', user_uuid, workspace_uuid;
    END IF;

    RETURN true;
END;
$$;
