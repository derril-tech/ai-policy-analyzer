import { Injectable } from '@nestjs/common';
import { newEnforcer } from 'casbin';
import { join } from 'path';

@Injectable()
export class RbacService {
  private enforcer: any;

  constructor() {
    this.initializeCasbin();
  }

  private async initializeCasbin() {
    try {
      // Load Casbin model and policy
      const modelPath = join(__dirname, 'casbin.model.conf');
      const policyPath = join(__dirname, 'casbin.policy.csv');

      this.enforcer = await newEnforcer(modelPath, policyPath);
      console.log('Casbin RBAC initialized successfully');
    } catch (error) {
      console.error('Failed to initialize Casbin:', error);
      throw error;
    }
  }

  async enforce(user: string, object: string, action: string, resourceRole?: string): Promise<boolean> {
    if (!this.enforcer) {
      throw new Error('Casbin enforcer not initialized');
    }

    try {
      if (resourceRole) {
        return await this.enforcer.enforce(user, object, action, resourceRole);
      } else {
        return await this.enforcer.enforce(user, object, action);
      }
    } catch (error) {
      console.error('Casbin enforcement error:', error);
      return false;
    }
  }

  async addRoleForUser(user: string, role: string): Promise<boolean> {
    if (!this.enforcer) {
      throw new Error('Casbin enforcer not initialized');
    }

    try {
      return await this.enforcer.addRoleForUser(user, role);
    } catch (error) {
      console.error('Failed to add role for user:', error);
      return false;
    }
  }

  async deleteRoleForUser(user: string, role: string): Promise<boolean> {
    if (!this.enforcer) {
      throw new Error('Casbin enforcer not initialized');
    }

    try {
      return await this.enforcer.deleteRoleForUser(user, role);
    } catch (error) {
      console.error('Failed to delete role for user:', error);
      return false;
    }
  }

  async getRolesForUser(user: string): Promise<string[]> {
    if (!this.enforcer) {
      throw new Error('Casbin enforcer not initialized');
    }

    try {
      return await this.enforcer.getRolesForUser(user);
    } catch (error) {
      console.error('Failed to get roles for user:', error);
      return [];
    }
  }

  async getUsersForRole(role: string): Promise<string[]> {
    if (!this.enforcer) {
      throw new Error('Casbin enforcer not initialized');
    }

    try {
      return await this.enforcer.getUsersForRole(role);
    } catch (error) {
      console.error('Failed to get users for role:', error);
      return [];
    }
  }

  async hasRoleForUser(user: string, role: string): Promise<boolean> {
    if (!this.enforcer) {
      throw new Error('Casbin enforcer not initialized');
    }

    try {
      const roles = await this.enforcer.getRolesForUser(user);
      return roles.includes(role);
    } catch (error) {
      console.error('Failed to check role for user:', error);
      return false;
    }
  }

  async addPolicy(sub: string, obj: string, act: string, resRole?: string): Promise<boolean> {
    if (!this.enforcer) {
      throw new Error('Casbin enforcer not initialized');
    }

    try {
      if (resRole) {
        return await this.enforcer.addPolicy(sub, obj, act, resRole);
      } else {
        return await this.enforcer.addPolicy(sub, obj, act);
      }
    } catch (error) {
      console.error('Failed to add policy:', error);
      return false;
    }
  }

  async removePolicy(sub: string, obj: string, act: string, resRole?: string): Promise<boolean> {
    if (!this.enforcer) {
      throw new Error('Casbin enforcer not initialized');
    }

    try {
      if (resRole) {
        return await this.enforcer.removePolicy(sub, obj, act, resRole);
      } else {
        return await this.enforcer.removePolicy(sub, obj, act);
      }
    } catch (error) {
      console.error('Failed to remove policy:', error);
      return false;
    }
  }

  // Workspace-specific permission checks
  async canAccessWorkspace(userId: string, workspaceId: string, action: string = 'read'): Promise<boolean> {
    const resourceRole = await this.getUserWorkspaceRole(userId, workspaceId);

    if (!resourceRole || resourceRole === 'none') {
      return false;
    }

    return await this.enforce(userId, 'workspace', action, resourceRole);
  }

  async canManageWorkspace(userId: string, workspaceId: string): Promise<boolean> {
    return await this.canAccessWorkspace(userId, workspaceId, 'write');
  }

  async canAccessRegulation(userId: string, workspaceId: string, action: string = 'read'): Promise<boolean> {
    const resourceRole = await this.getUserWorkspaceRole(userId, workspaceId);

    if (!resourceRole || resourceRole === 'none') {
      return false;
    }

    return await this.enforce(userId, '/v1/regulations', action.toUpperCase(), resourceRole);
  }

  async canExportData(userId: string, workspaceId: string): Promise<boolean> {
    const resourceRole = await this.getUserWorkspaceRole(userId, workspaceId);

    if (!resourceRole || resourceRole === 'none') {
      return false;
    }

    return await this.enforce(userId, '/v1/exports', 'POST', resourceRole);
  }

  private async getUserWorkspaceRole(userId: string, workspaceId: string): Promise<string> {
    // This would typically query the database to get the user's role in the workspace
    // For now, return a mock role based on user ID
    if (userId.includes('admin')) {
      return 'admin';
    } else if (userId.includes('org_admin')) {
      return 'org_admin';
    } else if (userId.includes('workspace_admin')) {
      return 'workspace_admin';
    } else {
      return 'member';
    }
  }

  // Permission validation helpers
  validateWorkspaceAccess(userId: string, workspaceId: string, requiredRole: string = 'member'): boolean {
    // This would be used in guards and interceptors
    // For now, return true for demonstration
    return true;
  }

  validateRegulationAccess(userId: string, regulationId: string, action: string = 'read'): boolean {
    // This would validate if user can access a specific regulation
    // For now, return true for demonstration
    return true;
  }

  validateQaAccess(userId: string, workspaceId: string): boolean {
    // This would validate if user can perform QA operations in a workspace
    // For now, return true for demonstration
    return true;
  }
}
