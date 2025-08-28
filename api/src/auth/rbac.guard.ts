import { Injectable, CanActivate, ExecutionContext, ForbiddenException } from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import { RbacService } from './rbac.service';

export interface RequiredPermission {
  object: string;
  action: string;
  resourceRole?: string;
}

@Injectable()
export class RbacGuard implements CanActivate {
  constructor(
    private reflector: Reflector,
    private rbacService: RbacService,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest();
    const user = request.user;

    // If no user is authenticated, deny access
    if (!user) {
      throw new ForbiddenException('Authentication required');
    }

    // Get required permissions from metadata
    const requiredPermissions = this.reflector.get<RequiredPermission[]>('permissions', context.getHandler()) || [];
    const requiredPermission = this.reflector.get<RequiredPermission>('permission', context.getHandler());

    let permissionsToCheck: RequiredPermission[] = [];

    if (requiredPermissions.length > 0) {
      permissionsToCheck = requiredPermissions;
    } else if (requiredPermission) {
      permissionsToCheck = [requiredPermission];
    } else {
      // No specific permissions required, allow access
      return true;
    }

    // Check each required permission
    for (const permission of permissionsToCheck) {
      const hasPermission = await this.checkPermission(user, permission, request);
      if (!hasPermission) {
        throw new ForbiddenException(
          `Insufficient permissions: ${permission.action} on ${permission.object}`
        );
      }
    }

    return true;
  }

  private async checkPermission(user: any, permission: RequiredPermission, request: any): Promise<boolean> {
    try {
      const userId = user.id || user.sub || user.userId;
      const resourceRole = permission.resourceRole || await this.determineResourceRole(userId, permission, request);

      return await this.rbacService.enforce(
        userId,
        permission.object,
        permission.action,
        resourceRole
      );
    } catch (error) {
      console.error('Permission check error:', error);
      return false;
    }
  }

  private async determineResourceRole(userId: string, permission: RequiredPermission, request: any): Promise<string> {
    // Extract workspace ID from request if available
    const workspaceId = this.extractWorkspaceId(request);

    if (workspaceId) {
      // This would query the database to get user's role in the workspace
      // For now, return a default role
      return 'member';
    }

    // Default resource role
    return 'member';
  }

  private extractWorkspaceId(request: any): string | null {
    // Try to extract workspace ID from various sources
    const body = request.body || {};
    const params = request.params || {};
    const query = request.query || {};

    return (
      body.workspace_id ||
      params.workspaceId ||
      query.workspace_id ||
      null
    );
  }
}

// Decorator for setting required permissions
import { SetMetadata } from '@nestjs/common';

export const RequirePermission = (object: string, action: string, resourceRole?: string) => {
  return SetMetadata('permission', { object, action, resourceRole });
};

export const RequirePermissions = (permissions: RequiredPermission[]) => {
  return SetMetadata('permissions', permissions);
};

// Common permission decorators
export const RequireWorkspaceRead = () => RequirePermission('workspace', 'read');
export const RequireWorkspaceWrite = () => RequirePermission('workspace', 'write');
export const RequireRegulationRead = () => RequirePermission('/v1/regulations', 'GET');
export const RequireRegulationWrite = () => RequirePermission('/v1/regulations', 'POST');
export const RequireQaAccess = () => RequirePermission('/v1/qa', 'POST');
export const RequireExportAccess = () => RequirePermission('/v1/exports', 'POST');
