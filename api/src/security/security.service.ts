import { Injectable } from '@nestjs/common';
import * as crypto from 'crypto';
import * as jwt from 'jsonwebtoken';

@Injectable()
export class SecurityService {
  private readonly signatureSecret: string;
  private readonly jwtSecret: string;

  constructor() {
    this.signatureSecret = process.env.SIGNATURE_SECRET || 'default-signature-secret-change-in-production';
    this.jwtSecret = process.env.JWT_SECRET || 'default-jwt-secret-change-in-production';
  }

  // Signed URL generation and validation
  generateSignedUrl(baseUrl: string, params: Record<string, any> = {}, expiresIn: number = 3600): string {
    const timestamp = Math.floor(Date.now() / 1000);
    const expires = timestamp + expiresIn;

    // Create payload for signing
    const payload = {
      ...params,
      exp: expires,
      iat: timestamp,
    };

    // Create signature
    const signature = this.createSignature(payload);

    // Build signed URL
    const queryParams = new URLSearchParams({
      ...params,
      exp: expires.toString(),
      sig: signature,
    });

    return `${baseUrl}?${queryParams.toString()}`;
  }

  validateSignedUrl(url: string): { isValid: boolean; params?: Record<string, any>; error?: string } {
    try {
      const urlObj = new URL(url);
      const params = Object.fromEntries(urlObj.searchParams.entries());

      const { exp, sig, ...payloadParams } = params;

      if (!exp || !sig) {
        return { isValid: false, error: 'Missing expiration or signature' };
      }

      const expires = parseInt(exp);
      const currentTime = Math.floor(Date.now() / 1000);

      if (currentTime > expires) {
        return { isValid: false, error: 'URL has expired' };
      }

      const payload = {
        ...payloadParams,
        exp: expires,
      };

      const expectedSignature = this.createSignature(payload);

      if (!crypto.timingSafeEqual(
        Buffer.from(sig, 'hex'),
        Buffer.from(expectedSignature, 'hex')
      )) {
        return { isValid: false, error: 'Invalid signature' };
      }

      return { isValid: true, params: payloadParams };
    } catch (error) {
      return { isValid: false, error: `Validation error: ${error.message}` };
    }
  }

  private createSignature(payload: Record<string, any>): string {
    const payloadString = JSON.stringify(payload);
    return crypto
      .createHmac('sha256', this.signatureSecret)
      .update(payloadString)
      .digest('hex');
  }

  // JWT token operations
  generateJwt(payload: Record<string, any>, expiresIn: string = '1h'): string {
    return jwt.sign(payload, this.jwtSecret, { expiresIn });
  }

  validateJwt(token: string): { isValid: boolean; payload?: any; error?: string } {
    try {
      const payload = jwt.verify(token, this.jwtSecret);
      return { isValid: true, payload };
    } catch (error) {
      return { isValid: false, error: error.message };
    }
  }

  // API Key management
  generateApiKey(prefix: string = 'ak'): string {
    const randomBytes = crypto.randomBytes(32);
    return `${prefix}_${randomBytes.toString('hex')}`;
  }

  hashApiKey(apiKey: string): string {
    return crypto.createHash('sha256').update(apiKey).digest('hex');
  }

  validateApiKey(providedKey: string, storedHash: string): boolean {
    const providedHash = this.hashApiKey(providedKey);
    return crypto.timingSafeEqual(
      Buffer.from(providedHash, 'hex'),
      Buffer.from(storedHash, 'hex')
    );
  }

  // Encryption/Decryption for sensitive data
  encryptData(data: string): string {
    const algorithm = 'aes-256-cbc';
    const key = crypto.scryptSync(this.signatureSecret, 'salt', 32);
    const iv = crypto.randomBytes(16);

    const cipher = crypto.createCipher(algorithm, key);
    let encrypted = cipher.update(data, 'utf8', 'hex');
    encrypted += cipher.final('hex');

    return `${iv.toString('hex')}:${encrypted}`;
  }

  decryptData(encryptedData: string): string {
    const algorithm = 'aes-256-cbc';
    const key = crypto.scryptSync(this.signatureSecret, 'salt', 32);

    const [ivHex, encrypted] = encryptedData.split(':');
    const iv = Buffer.from(ivHex, 'hex');

    const decipher = crypto.createDecipher(algorithm, key);
    let decrypted = decipher.update(encrypted, 'hex', 'utf8');
    decrypted += decipher.final('utf8');

    return decrypted;
  }

  // Password hashing
  hashPassword(password: string): string {
    const salt = crypto.randomBytes(32);
    const hash = crypto.pbkdf2Sync(password, salt, 100000, 64, 'sha512');

    return `${salt.toString('hex')}:${hash.toString('hex')}`;
  }

  validatePassword(password: string, storedHash: string): boolean {
    const [saltHex, hashHex] = storedHash.split(':');
    const salt = Buffer.from(saltHex, 'hex');
    const storedHashBuffer = Buffer.from(hashHex, 'hex');

    const hash = crypto.pbkdf2Sync(password, salt, 100000, 64, 'sha512');

    return crypto.timingSafeEqual(hash, storedHashBuffer);
  }

  // Generate secure random tokens
  generateSecureToken(length: number = 32): string {
    return crypto.randomBytes(length).toString('hex');
  }

  // CSRF token generation and validation
  generateCsrfToken(): string {
    return this.generateSecureToken(32);
  }

  validateCsrfToken(token: string, storedToken: string): boolean {
    if (!token || !storedToken) {
      return false;
    }

    return crypto.timingSafeEqual(
      Buffer.from(token, 'hex'),
      Buffer.from(storedToken, 'hex')
    );
  }

  // Input sanitization
  sanitizeInput(input: string): string {
    if (!input) return '';

    // Remove potentially dangerous characters
    return input
      .replace(/[<>]/g, '') // Remove angle brackets
      .replace(/javascript:/gi, '') // Remove javascript: protocol
      .replace(/on\w+=/gi, '') // Remove event handlers
      .trim();
  }

  // Rate limiting helpers
  generateRateLimitKey(identifier: string, action: string): string {
    return crypto.createHash('sha256')
      .update(`${identifier}:${action}`)
      .digest('hex');
  }

  // Security audit logging
  logSecurityEvent(event: {
    type: string;
    userId?: string;
    ipAddress?: string;
    userAgent?: string;
    details?: Record<string, any>;
  }): void {
    const logEntry = {
      timestamp: new Date().toISOString(),
      event_type: event.type,
      user_id: event.userId || 'anonymous',
      ip_address: event.ipAddress || 'unknown',
      user_agent: event.userAgent || 'unknown',
      details: event.details || {},
    };

    // In a real implementation, this would write to a security audit log
    // For now, we'll log to console with a security prefix
    console.log('[SECURITY_AUDIT]', JSON.stringify(logEntry));
  }

  // Validate file upload security
  validateFileUpload(file: {
    filename: string;
    mimetype: string;
    size: number;
  }): { isValid: boolean; error?: string } {
    // Check file extension
    const allowedExtensions = ['.pdf', '.docx', '.csv', '.json', '.txt'];
    const fileExt = file.filename.toLowerCase().substring(file.filename.lastIndexOf('.'));

    if (!allowedExtensions.includes(fileExt)) {
      return { isValid: false, error: 'File type not allowed' };
    }

    // Check MIME type
    const allowedMimeTypes = [
      'application/pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'text/csv',
      'application/json',
      'text/plain'
    ];

    if (!allowedMimeTypes.includes(file.mimetype)) {
      return { isValid: false, error: 'MIME type not allowed' };
    }

    // Check file size (max 10MB)
    const maxSize = 10 * 1024 * 1024;
    if (file.size > maxSize) {
      return { isValid: false, error: 'File too large' };
    }

    return { isValid: true };
  }
}
