# Design a voting system for contestants
_Exported on 11/5/2025 at 12:46:06 GMT+2 from Cursor (2.0.34)_

---

**User**

Make only design for this but without implementation : Build a simplified “America’s Got Talent” voting system. The front end presents a single text input where a user enters a contestant’s last name and submits a vote.

Frontend Scope

One text input and a submit button

Display success or error only

Backend Scope

Backend must enforce vote integrity and prevent casual fraud. It must accept a text vote, normalize and validate the candidate, generate or verify a server-issued token tied to a hashed device fingerprint, and track votes so each device can vote once per candidate and no more than three total. It must detect and throttle suspicious repeat attempts via IP-aware rate limiting and short-term caching and fall back to CAPTCHA or SMS verification for high-risk cases.

---

**Cursor**


Creating design-only documentation for the voting system. Drafting architecture, UI/UX specs, API design, security measures, and data models.


```markdown
# America's Got Talent Voting System - Design Document

## 1. System Overview

### 1.1 Purpose
A secure, fraud-resistant voting system that allows users to vote for contestants by entering their last name, with comprehensive anti-fraud mechanisms and device-based vote tracking.

### 1.2 Core Requirements
- **Frontend**: Simple text input with submit button, minimal UI
- **Backend**: Vote integrity enforcement, device fingerprinting, rate limiting, fraud detection
- **Constraints**: One vote per candidate per device, maximum 3 total votes per device
- **Security**: IP-based rate limiting, caching, CAPTCHA/SMS verification for high-risk cases

---

## 2. Frontend Design

### 2.1 UI Components

#### 2.1.1 Main Voting Interface
```
┌─────────────────────────────────────┐
│  America's Got Talent - Voting      │
│                                     │
│  Enter Contestant's Last Name:      │
│  ┌───────────────────────────────┐ │
│  │                               │ │
│  └───────────────────────────────┘ │
│                                     │
│  [    Submit Vote    ]              │
│                                     │
└─────────────────────────────────────┘
```

#### 2.1.2 Success State
```
┌─────────────────────────────────────┐
│  ✓ Vote successfully recorded!      │
│                                     │
│  Enter Contestant's Last Name:      │
│  ┌───────────────────────────────┐ │
│  │                               │ │
│  └───────────────────────────────┘ │
│                                     │
│  [    Submit Vote    ]              │
└─────────────────────────────────────┘
```

#### 2.1.3 Error State
```
┌─────────────────────────────────────┐
│  ✗ Error: [Error message]          │
│                                     │
│  Enter Contestant's Last Name:      │
│  ┌───────────────────────────────┐ │
│  │                               │ │
│  └───────────────────────────────┘ │
│                                     │
│  [    Submit Vote    ]              │
└─────────────────────────────────────┘
```

### 2.2 Component Specifications

#### Text Input Field
- **Type**: Single-line text input
- **Placeholder**: "Enter last name"
- **Validation**: Client-side trim of whitespace
- **Auto-focus**: On page load
- **Max length**: 50 characters (reasonable limit)
- **Case handling**: User can type any case, backend handles normalization

#### Submit Button
- **State**: Disabled during submission (prevents double-clicks)
- **Loading state**: Show spinner/text during API call
- **Re-enable**: After response received

#### Success/Error Display
- **Position**: Above the input field
- **Style**: 
  - Success: Green text with checkmark icon
  - Error: Red text with X icon
- **Duration**: Auto-dismiss after 5 seconds (optional)
- **Persistence**: Can be manually dismissed by user

### 2.3 User Flow
1. User lands on page
2. Input field is auto-focused
3. User types contestant's last name
4. User clicks "Submit Vote" or presses Enter
5. Button shows loading state
6. Success/error message displays
7. Input field clears (on success)
8. User can submit another vote (if limits allow)

### 2.4 Frontend Architecture

#### Technology Stack (Reference Only)
- **Framework**: React/Vue/Angular or vanilla JS
- **HTTP Client**: Axios/Fetch
- **State Management**: Local component state

#### API Integration
- **Endpoint**: `POST /api/vote`
- **Request Body**: 
  ```json
  {
    "candidateLastName": "Smith",
    "deviceToken": "generated-or-stored-token",
    "deviceFingerprint": "hashed-fingerprint"
  }
  ```
- **Response Handling**:
  - Success (200): Show success message
  - Client Error (400): Show error message
  - Rate Limit (429): Show rate limit message
  - Server Error (500): Show generic error message

---

## 3. Backend Design

### 3.1 System Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│         API Gateway                 │
│  - Request validation               │
│  - Initial rate limiting            │
└──────┬──────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────┐
│      Vote Processing Service        │
│  - Candidate normalization          │
│  - Device token management          │
│  - Vote validation                  │
│  - Fraud detection                  │
└──────┬──────────────────────────────┘
       │
       ├──────────────────┬──────────────────┐
       ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│   Database   │  │   Cache      │  │   Rate       │
│   (Votes)    │  │   (Redis)    │  │   Limiter    │
└──────────────┘  └──────────────┘  └──────────────┘
```

### 3.2 API Endpoints

#### 3.2.1 POST /api/vote
**Purpose**: Submit a vote for a contestant

**Request Headers**:
```
Content-Type: application/json
User-Agent: [browser info]
X-Forwarded-For: [IP address]
```

**Request Body**:
```json
{
  "candidateLastName": "Smith",
  "deviceToken": "uuid-or-null-if-first-request",
  "deviceFingerprint": "hashed-device-fingerprint"
}
```

**Response Codes**:
- `200 OK`: Vote successfully recorded
  ```json
  {
    "success": true,
    "message": "Vote recorded successfully",
    "deviceToken": "new-or-existing-token",
    "votesRemaining": 2
  }
  ```
- `400 Bad Request`: Invalid input, invalid candidate, or validation error
  ```json
  {
    "success": false,
    "error": "Invalid candidate name",
    "code": "INVALID_CANDIDATE"
  }
  ```
- `403 Forbidden`: Vote limit exceeded or fraud detected
  ```json
  {
    "success": false,
    "error": "Maximum votes per device exceeded",
    "code": "VOTE_LIMIT_EXCEEDED",
    "requiresVerification": true,
    "verificationType": "CAPTCHA" // or "SMS"
  }
  ```
- `429 Too Many Requests`: Rate limit exceeded
  ```json
  {
    "success": false,
    "error": "Too many requests. Please try again later.",
    "code": "RATE_LIMIT_EXCEEDED",
    "retryAfter": 60
  }
  ```
- `500 Internal Server Error`: Server error
  ```json
  {
    "success": false,
    "error": "Internal server error",
    "code": "SERVER_ERROR"
  }
  ```

#### 3.2.2 GET /api/candidates
**Purpose**: (Optional) Retrieve list of valid candidates for client-side validation

**Response**:
```json
{
  "candidates": [
    {"id": 1, "firstName": "John", "lastName": "Smith"},
    {"id": 2, "firstName": "Jane", "lastName": "Doe"}
  ]
}
```

#### 3.2.3 POST /api/verify-captcha
**Purpose**: Verify CAPTCHA challenge for high-risk votes

**Request Body**:
```json
{
  "captchaToken": "user-provided-captcha-token",
  "deviceToken": "device-token",
  "candidateLastName": "Smith"
}
```

#### 3.2.4 POST /api/verify-sms
**Purpose**: Verify SMS code for high-risk votes

**Request Body**:
```json
{
  "smsCode": "123456",
  "deviceToken": "device-token",
  "phoneNumber": "+1234567890",
  "candidateLastName": "Smith"
}
```

---

## 4. Data Models

### 4.1 Vote Record
```sql
CREATE TABLE votes (
    id UUID PRIMARY KEY,
    device_token UUID NOT NULL,
    device_fingerprint_hash VARCHAR(64) NOT NULL,
    candidate_id INT NOT NULL,
    ip_address VARCHAR(45) NOT NULL, -- Supports IPv6
    user_agent TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    is_verified BOOLEAN DEFAULT FALSE,
    verification_type VARCHAR(20), -- 'CAPTCHA', 'SMS', or NULL
    INDEX idx_device_token (device_token),
    INDEX idx_device_fingerprint (device_fingerprint_hash),
    INDEX idx_ip_address (ip_address),
    INDEX idx_candidate_id (candidate_id),
    INDEX idx_created_at (created_at)
);
```

### 4.2 Device Token
```sql
CREATE TABLE device_tokens (
    token UUID PRIMARY KEY,
    device_fingerprint_hash VARCHAR(64) NOT NULL UNIQUE,
    ip_address VARCHAR(45),
    first_seen TIMESTAMP NOT NULL DEFAULT NOW(),
    last_seen TIMESTAMP NOT NULL DEFAULT NOW(),
    total_votes INT DEFAULT 0,
    is_blocked BOOLEAN DEFAULT FALSE,
    block_reason VARCHAR(255),
    INDEX idx_fingerprint (device_fingerprint_hash),
    INDEX idx_last_seen (last_seen)
);
```

### 4.3 Candidate
```sql
CREATE TABLE candidates (
    id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    normalized_last_name VARCHAR(100) NOT NULL, -- Lowercase, trimmed
    is_active BOOLEAN DEFAULT TRUE,
    UNIQUE KEY unique_normalized_name (normalized_last_name),
    INDEX idx_normalized_name (normalized_last_name)
);
```

### 4.4 Rate Limit Tracking
```sql
CREATE TABLE rate_limit_log (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    ip_address VARCHAR(45) NOT NULL,
    endpoint VARCHAR(100) NOT NULL,
    request_count INT DEFAULT 1,
    window_start TIMESTAMP NOT NULL,
    window_end TIMESTAMP NOT NULL,
    INDEX idx_ip_window (ip_address, window_start, window_end)
);
```

### 4.5 SMS Verification
```sql
CREATE TABLE sms_verifications (
    id UUID PRIMARY KEY,
    device_token UUID NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    verification_code VARCHAR(6) NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    is_verified BOOLEAN DEFAULT FALSE,
    attempts INT DEFAULT 0,
    candidate_last_name VARCHAR(100),
    INDEX idx_device_token (device_token),
    INDEX idx_expires_at (expires_at)
);
```

---

## 5. Core Algorithms and Logic

### 5.1 Candidate Normalization
```
FUNCTION normalizeCandidateName(input):
    // Remove leading/trailing whitespace
    normalized = TRIM(input)
    
    // Convert to lowercase
    normalized = LOWER(normalized)
    
    // Remove special characters (keep only letters, spaces, hyphens)
    normalized = REMOVE_SPECIAL_CHARS(normalized)
    
    // Collapse multiple spaces to single space
    normalized = COLLAPSE_SPACES(normalized)
    
    // Handle common variations
    normalized = HANDLE_VARIATIONS(normalized)
        // e.g., "O'Brien" -> "obrien"
        // e.g., "McDonald" -> "mcdonald"
    
    RETURN normalized
```

### 5.2 Candidate Validation
```
FUNCTION validateCandidate(normalizedLastName):
    // Check if normalized name exists in candidates table
    candidate = DATABASE.query(
        "SELECT * FROM candidates WHERE normalized_last_name = ?",
        normalizedLastName
    )
    
    IF candidate IS NULL:
        RETURN {valid: false, error: "Candidate not found"}
    
    IF NOT candidate.is_active:
        RETURN {valid: false, error: "Candidate is not active"}
    
    RETURN {valid: true, candidate: candidate}
```

### 5.3 Device Fingerprinting
```
FUNCTION generateDeviceFingerprint(request):
    // Collect device characteristics
    userAgent = request.headers["User-Agent"]
    screenResolution = request.body.screenResolution // if provided
    timezone = request.body.timezone // if provided
    language = request.headers["Accept-Language"]
    platform = EXTRACT_PLATFORM(userAgent)
    
    // Create fingerprint string
    fingerprintString = CONCATENATE(
        userAgent,
        screenResolution,
        timezone,
        language,
        platform
    )
    
    // Hash using SHA-256
    fingerprintHash = SHA256(fingerprintString)
    
    RETURN fingerprintHash
```

### 5.4 Device Token Management
```
FUNCTION getOrCreateDeviceToken(deviceFingerprintHash, request):
    // Check if token exists for this fingerprint
    existingToken = DATABASE.query(
        "SELECT * FROM device_tokens WHERE device_fingerprint_hash = ?",
        deviceFingerprintHash
    )
    
    IF existingToken IS NOT NULL:
        // Update last_seen timestamp
        DATABASE.update(
            "UPDATE device_tokens SET last_seen = NOW() WHERE token = ?",
            existingToken.token
        )
        
        IF existingToken.is_blocked:
            RETURN {error: "Device is blocked", token: null}
        
        RETURN {token: existingToken.token, isNew: false}
    
    // Create new token
    newToken = GENERATE_UUID()
    ipAddress = EXTRACT_IP(request)
    
    DATABASE.insert(
        "INSERT INTO device_tokens (token, device_fingerprint_hash, ip_address, first_seen, last_seen) VALUES (?, ?, ?, NOW(), NOW())",
        newToken, deviceFingerprintHash, ipAddress
    )
    
    RETURN {token: newToken, isNew: true}
```

### 5.5 Vote Validation Logic
```
FUNCTION validateVote(deviceToken, candidateId):
    // Check: Has device already voted for this candidate?
    existingVote = DATABASE.query(
        "SELECT * FROM votes WHERE device_token = ? AND candidate_id = ?",
        deviceToken, candidateId
    )
    
    IF existingVote IS NOT NULL:
        RETURN {
            valid: false,
            error: "Already voted for this candidate",
            code: "DUPLICATE_VOTE"
        }
    
    // Check: How many total votes has this device cast?
    totalVotes = DATABASE.query(
        "SELECT COUNT(*) FROM votes WHERE device_token = ?",
        deviceToken
    )
    
    IF totalVotes >= 3:
        RETURN {
            valid: false,
            error: "Maximum votes per device exceeded",
            code: "VOTE_LIMIT_EXCEEDED",
            requiresVerification: true
        }
    
    RETURN {valid: true, votesRemaining: 3 - totalVotes}
```

### 5.6 Rate Limiting Algorithm
```
FUNCTION checkRateLimit(ipAddress, endpoint):
    // Sliding window rate limiting
    windowSize = 60 seconds // 1 minute window
    maxRequests = 10 // per window
    
    currentTime = NOW()
    windowStart = currentTime - windowSize
    
    // Get request count for this IP in current window
    requestCount = DATABASE.query(
        "SELECT SUM(request_count) FROM rate_limit_log 
         WHERE ip_address = ? 
         AND endpoint = ? 
         AND window_start >= ?",
        ipAddress, endpoint, windowStart
    )
    
    IF requestCount >= maxRequests:
        // Calculate retry-after
        oldestRequest = DATABASE.query(
            "SELECT MIN(window_start) FROM rate_limit_log 
             WHERE ip_address = ? AND endpoint = ?",
            ipAddress, endpoint
        )
        retryAfter = (oldestRequest + windowSize) - currentTime
        
        RETURN {
            allowed: false,
            retryAfter: retryAfter,
            reason: "Rate limit exceeded"
        }
    
    // Log this request
    DATABASE.insert(
        "INSERT INTO rate_limit_log (ip_address, endpoint, window_start, window_end) 
         VALUES (?, ?, ?, ?)",
        ipAddress, endpoint, windowStart, windowStart + windowSize
    )
    
    RETURN {allowed: true}
```

### 5.7 Fraud Detection Heuristics
```
FUNCTION detectFraud(deviceToken, request, candidateId):
    riskScore = 0
    riskFactors = []
    
    // Factor 1: Multiple votes in short time
    recentVotes = DATABASE.query(
        "SELECT COUNT(*) FROM votes 
         WHERE device_token = ? 
         AND created_at > DATE_SUB(NOW(), INTERVAL 5 MINUTE)",
        deviceToken
    )
    IF recentVotes >= 2:
        riskScore += 30
        riskFactors.append("Multiple rapid votes")
    
    // Factor 2: Different IP addresses for same device
    ipHistory = DATABASE.query(
        "SELECT DISTINCT ip_address FROM votes 
         WHERE device_token = ? 
         AND created_at > DATE_SUB(NOW(), INTERVAL 1 HOUR)",
        deviceToken
    )
    IF COUNT(ipHistory) > 1:
        riskScore += 40
        riskFactors.append("IP address changed")
    
    // Factor 3: High request rate from IP
    ipRequests = DATABASE.query(
        "SELECT COUNT(*) FROM rate_limit_log 
         WHERE ip_address = ? 
         AND window_start > DATE_SUB(NOW(), INTERVAL 1 MINUTE)",
        EXTRACT_IP(request)
    )
    IF ipRequests > 20:
        riskScore += 25
        riskFactors.append("High IP request rate")
    
    // Factor 4: Suspicious user agent
    userAgent = request.headers["User-Agent"]
    IF IS_SUSPICIOUS_USER_AGENT(userAgent):
        riskScore += 15
        riskFactors.append("Suspicious user agent")
    
    // Factor 5: Multiple device tokens from same IP
    deviceTokensFromIP = DATABASE.query(
        "SELECT COUNT(DISTINCT device_token) FROM votes 
         WHERE ip_address = ? 
         AND created_at > DATE_SUB(NOW(), INTERVAL 1 HOUR)",
        EXTRACT_IP(request)
    )
    IF deviceTokensFromIP > 5:
        riskScore += 35
        riskFactors.append("Multiple devices from same IP")
    
    // Determine action based on risk score
    IF riskScore >= 70:
        RETURN {
            isHighRisk: true,
            requiresVerification: true,
            verificationType: "SMS", // Highest security
            riskScore: riskScore,
            riskFactors: riskFactors
        }
    ELSE IF riskScore >= 40:
        RETURN {
            isHighRisk: true,
            requiresVerification: true,
            verificationType: "CAPTCHA",
            riskScore: riskScore,
            riskFactors: riskFactors
        }
    
    RETURN {
        isHighRisk: false,
        requiresVerification: false,
        riskScore: riskScore,
        riskFactors: riskFactors
    }
```

### 5.8 Main Vote Processing Flow
```
FUNCTION processVote(request):
    // Step 1: Rate limiting check
    ipAddress = EXTRACT_IP(request)
    rateLimitCheck = checkRateLimit(ipAddress, "/api/vote")
    IF NOT rateLimitCheck.allowed:
        RETURN 429 response with retryAfter
    
    // Step 2: Validate request body
    candidateLastName = request.body.candidateLastName
    IF candidateLastName IS EMPTY:
        RETURN 400 response with "Invalid input"
    
    // Step 3: Normalize candidate name
    normalizedName = normalizeCandidateName(candidateLastName)
    
    // Step 4: Validate candidate exists
    candidateValidation = validateCandidate(normalizedName)
    IF NOT candidateValidation.valid:
        RETURN 400 response with candidateValidation.error
    
    candidate = candidateValidation.candidate
    
    // Step 5: Generate/verify device fingerprint
    deviceFingerprint = generateDeviceFingerprint(request)
    
    // Step 6: Get or create device token
    deviceTokenResult = getOrCreateDeviceToken(deviceFingerprint, request)
    IF deviceTokenResult.error:
        RETURN 403 response with deviceTokenResult.error
    
    deviceToken = deviceTokenResult.token
    
    // Step 7: Fraud detection
    fraudCheck = detectFraud(deviceToken, request, candidate.id)
    IF fraudCheck.isHighRisk AND NOT request.body.verificationToken:
        // Return 403 with verification requirement
        RETURN 403 response with {
            error: "Additional verification required",
            requiresVerification: true,
            verificationType: fraudCheck.verificationType
        }
    
    // Step 8: Verify CAPTCHA/SMS if provided
    IF request.body.verificationToken:
        verificationResult = verifyChallenge(
            request.body.verificationToken,
            deviceToken,
            fraudCheck.verificationType
        )
        IF NOT verificationResult.valid:
            RETURN 403 response with "Verification failed"
    
    // Step 9: Validate vote constraints
    voteValidation = validateVote(deviceToken, candidate.id)
    IF NOT voteValidation.valid:
        IF voteValidation.requiresVerification:
            RETURN 403 response with verification requirement
        RETURN 403 response with voteValidation.error
    
    // Step 10: Record vote
    voteId = GENERATE_UUID()
    DATABASE.insert(
        "INSERT INTO votes (id, device_token, device_fingerprint_hash, candidate_id, ip_address, user_agent, is_verified, verification_type) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        voteId, deviceToken, deviceFingerprint, candidate.id, ipAddress, 
        request.headers["User-Agent"], 
        fraudCheck.requiresVerification,
        fraudCheck.verificationType
    )
    
    // Step 11: Update device token vote count
    DATABASE.update(
        "UPDATE device_tokens SET total_votes = total_votes + 1, last_seen = NOW() WHERE token = ?",
        deviceToken
    )
    
    // Step 12: Cache vote in Redis (short-term, 5 minutes)
    CACHE.set(
        "vote:" + deviceToken + ":" + candidate.id,
        voteId,
        TTL: 300 seconds
    )
    
    // Step 13: Return success
    RETURN 200 response with {
        success: true,
        message: "Vote recorded successfully",
        deviceToken: deviceToken,
        votesRemaining: voteValidation.votesRemaining
    }
```

---

## 6. Caching Strategy

### 6.1 Cache Layers

#### Layer 1: Vote Validation Cache (Redis)
- **Key**: `vote:{deviceToken}:{candidateId}`
- **Value**: Vote ID or "EXISTS" flag
- **TTL**: 5 minutes
- **Purpose**: Quick duplicate vote detection

#### Layer 2: Device Vote Count Cache (Redis)
- **Key**: `device:{deviceToken}:vote_count`
- **Value**: Integer count
- **TTL**: 10 minutes
- **Purpose**: Fast lookup of total votes per device

#### Layer 3: Rate Limit Cache (Redis)
- **Key**: `ratelimit:{ipAddress}:{endpoint}:{windowStart}`
- **Value**: Request count
- **TTL**: 60 seconds (matches window size)
- **Purpose**: Efficient rate limiting without database hits

#### Layer 4: Candidate Lookup Cache (Redis)
- **Key**: `candidate:{normalizedLastName}`
- **Value**: Candidate JSON object
- **TTL**: 1 hour
- **Purpose**: Fast candidate validation

### 6.2 Cache Invalidation
- Vote caches invalidated on new vote submission
- Device vote count cache updated incrementally
- Rate limit cache auto-expires based on TTL
- Candidate cache invalidated on candidate updates

---

## 7. Security Measures

### 7.1 Device Fingerprinting
- **Components**: User-Agent, Screen Resolution, Timezone, Language, Platform
- **Hashing**: SHA-256 one-way hash
- **Storage**: Only hashed values stored, never plaintext
- **Privacy**: No personally identifiable information collected

### 7.2 Token Management
- **Generation**: UUID v4 (cryptographically random)
- **Storage**: Server-side only, never exposed in client logs
- **Lifetime**: Persistent until device is blocked
- **Rotation**: Tokens do not rotate, but device fingerprint must match

### 7.3 IP Address Handling
- **Storage**: IPv4 and IPv6 supported
- **Privacy**: Logged for fraud detection only
- **Anonymization**: Consider IP masking after 30 days for GDPR compliance

### 7.4 Input Validation
- **Sanitization**: All inputs trimmed and validated
- **SQL Injection**: Parameterized queries only
- **XSS Prevention**: No user-generated content displayed
- **Length Limits**: Enforced at both client and server

### 7.5 CAPTCHA Integration
- **Provider**: Google reCAPTCHA v3 or hCaptcha
- **Trigger**: Risk score >= 40
- **Flow**: 
  1. Client requests vote
  2. Server responds with verification requirement
  3. Client loads CAPTCHA widget
  4. Client submits vote with CAPTCHA token
  5. Server verifies token with CAPTCHA provider

### 7.6 SMS Verification
- **Provider**: Twilio, AWS SNS, or similar
- **Trigger**: Risk score >= 70
- **Flow**:
  1. Client requests vote
  2. Server responds with SMS verification requirement
  3. Client submits phone number
  4. Server sends 6-digit code via SMS
  5. Client submits code with vote
  6. Server verifies code and processes vote
- **Code Expiry**: 10 minutes
- **Max Attempts**: 3 attempts per code

---

## 8. Error Handling

### 8.1 Error Categories

#### Client Errors (4xx)
- **400 Bad Request**: Invalid input, malformed request
- **403 Forbidden**: Vote limit exceeded, fraud detected, device blocked
- **404 Not Found**: Candidate not found
- **429 Too Many Requests**: Rate limit exceeded

#### Server Errors (5xx)
- **500 Internal Server Error**: Unexpected server error
- **503 Service Unavailable**: Database unavailable, cache unavailable

### 8.2 Error Response Format
```json
{
  "success": false,
  "error": "Human-readable error message",
  "code": "ERROR_CODE",
  "details": {
    // Additional context if needed
  }
}
```

### 8.3 Logging
- All errors logged with:
  - Timestamp
  - Error code
  - Request details (IP, device token, candidate)
  - Stack trace (for server errors)
  - User context (if available)

---

## 9. Monitoring and Observability

### 9.1 Key Metrics
- **Vote submission rate**: Votes per minute
- **Success rate**: Percentage of successful votes
- **Error rate**: Percentage of failed votes by error type
- **Rate limit hits**: Number of rate-limited requests
- **Fraud detection rate**: Number of high-risk votes detected
- **Verification completion rate**: CAPTCHA/SMS verification success rate
- **Device token creation rate**: New devices per hour

### 9.2 Alerts
- **High error rate**: > 5% error rate over 5 minutes
- **Unusual vote patterns**: Sudden spike in votes from single IP/device
- **Database connection issues**: Connection pool exhaustion
- **Rate limit abuse**: > 100 rate limit hits per minute
- **Verification failures**: > 50% verification failure rate

### 9.3 Dashboards
- Real-time vote count
- Vote distribution by candidate
- Geographic distribution (if IP geolocation enabled)
- Fraud detection trends
- System health metrics

---

## 10. Scalability Considerations

### 10.1 Database
- **Indexing**: All query paths indexed
- **Partitioning**: Consider partitioning votes table by date if volume is high
- **Read Replicas**: For reporting/analytics queries
- **Connection Pooling**: Limit and manage database connections

### 10.2 Caching
- **Redis Cluster**: For high availability
- **Cache Warming**: Pre-populate candidate cache
- **Cache Fallback**: Graceful degradation if cache unavailable

### 10.3 Rate Limiting
- **Distributed Rate Limiting**: Use Redis for cross-server rate limiting
- **Sliding Window**: More accurate than fixed window
- **IP Whitelisting**: For legitimate high-volume sources (if needed)

### 10.4 Load Balancing
- **Horizontal Scaling**: Stateless API servers
- **Session Affinity**: Not required (stateless design)
- **Health Checks**: Monitor server health

---

## 11. Testing Strategy (Design)

### 11.1 Unit Tests
- Candidate normalization logic
- Device fingerprint generation
- Vote validation logic
- Rate limiting calculations
- Fraud detection scoring

### 11.2 Integration Tests
- End-to-end vote submission
- Device token creation and retrieval
- Database vote recording
- Cache interactions
- CAPTCHA/SMS verification flows

### 11.3 Load Tests
- High concurrent vote submissions
- Rate limiting under load
- Database performance under load
- Cache performance under load

### 11.4 Security Tests
- SQL injection attempts
- XSS attempts
- Rate limit bypass attempts
- Device fingerprint spoofing attempts
- Token manipulation attempts

---

## 12. Deployment Considerations

### 12.1 Environment Variables
- Database connection strings
- Redis connection strings
- CAPTCHA provider API keys
- SMS provider API keys
- Rate limit thresholds
- Fraud detection thresholds

### 12.2 Configuration
- Rate limit windows and thresholds
- Fraud detection weights
- Cache TTL values
- Verification provider settings
- Candidate list (seed data)

### 12.3 Database Migrations
- Schema versioning
- Migration scripts
- Rollback procedures
- Data seeding scripts

---

## 13. Future Enhancements (Out of Scope)

### 13.1 Potential Features
- Real-time vote count display
- Vote analytics dashboard
- Email verification option
- Social media login integration
- Vote history for users
- Contestant profiles
- Voting period restrictions

### 13.2 Advanced Security
- Machine learning-based fraud detection
- Behavioral analysis
- Geographic voting restrictions
- Device attestation (WebAuthn)
- Blockchain-based vote immutability

---

## 14. API Request/Response Examples

### 14.1 Successful First Vote
**Request**:
```http
POST /api/vote HTTP/1.1
Content-Type: application/json

{
  "candidateLastName": "Smith",
  "deviceToken": null,
  "deviceFingerprint": "a1b2c3d4e5f6..."
}
```

**Response**:
```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "success": true,
  "message": "Vote recorded successfully",
  "deviceToken": "550e8400-e29b-41d4-a716-446655440000",
  "votesRemaining": 2
}
```

### 14.2 Vote with CAPTCHA Requirement
**Request**:
```http
POST /api/vote HTTP/1.1
Content-Type: application/json

{
  "candidateLastName": "Doe",
  "deviceToken": "550e8400-e29b-41d4-a716-446655440000",
  "deviceFingerprint": "a1b2c3d4e5f6..."
}
```

**Response**:
```http
HTTP/1.1 403 Forbidden
Content-Type: application/json

{
  "success": false,
  "error": "Additional verification required",
  "code": "VERIFICATION_REQUIRED",
  "requiresVerification": true,
  "verificationType": "CAPTCHA",
  "riskScore": 45
}
```

**Follow-up Request with CAPTCHA**:
```http
POST /api/vote HTTP/1.1
Content-Type: application/json

{
  "candidateLastName": "Doe",
  "deviceToken": "550e8400-e29b-41d4-a716-446655440000",
  "deviceFingerprint": "a1b2c3d4e5f6...",
  "verificationToken": "03AGdBq24..."
}
```

### 14.3 Rate Limited Request
**Response**:
```http
HTTP/1.1 429 Too Many Requests
Content-Type: application/json
Retry-After: 45

{
  "success": false,
  "error": "Too many requests. Please try again later.",
  "code": "RATE_LIMIT_EXCEEDED",
  "retryAfter": 45
}
```

### 14.4 Duplicate Vote Attempt
**Response**:
```http
HTTP/1.1 403 Forbidden
Content-Type: application/json

{
  "success": false,
  "error": "Already voted for this candidate",
  "code": "DUPLICATE_VOTE"
}
```

---

## 15. Architecture Diagrams

### 15.1 Request Flow Diagram
```
Client
  │
  ├─> POST /api/vote
  │     │
  │     ├─> API Gateway (Rate Limit Check)
  │     │     │
  │     │     ├─> Rate Limit Exceeded? ──> 429 Response
  │     │     │
  │     │     └─> Pass to Vote Service
  │     │           │
  │     │           ├─> Normalize Candidate Name
  │     │           │     │
  │     │           │     ├─> Validate Candidate ──> Not Found? ──> 400 Response
  │     │           │     │
  │     │           │     └─> Generate Device Fingerprint
  │     │           │           │
  │     │           │           ├─> Get/Create Device Token
  │     │           │           │     │
  │     │           │           │     ├─> Device Blocked? ──> 403 Response
  │     │           │           │     │
  │     │           │           │     └─> Fraud Detection
  │     │           │           │           │
  │     │           │           │           ├─> High Risk + No Verification? ──> 403 (Require Verification)
  │     │           │           │           │
  │     │           │           │           └─> Verify Challenge (if provided)
  │     │           │           │                 │
  │     │           │           │                 ├─> Verification Failed? ──> 403 Response
  │     │           │           │                 │
  │     │           │           │                 └─> Validate Vote Constraints
  │     │           │           │                       │
  │     │           │           │                       ├─> Already Voted? ──> 403 Response
  │     │           │           │                       │
  │     │           │           │                       ├─> Max Votes? ──> 403 Response
  │     │           │           │                       │
  │     │           │           │                       └─> Record Vote
  │     │           │           │                             │
  │     │           │           │                             ├─> Update Database
  │     │           │           │                             │
  │     │           │           │                             ├─> Update Cache
  │     │           │           │                             │
  │     │           │           │                             └─> 200 Success Response
```

---

## 16. Summary

This design document provides a comprehensive blueprint for a secure, fraud-resistant voting system that:

1. **Frontend**: Simple, minimal UI with text input and submit button
2. **Backend**: Robust vote processing with device fingerprinting, token management, rate limiting, and fraud detection
3. **Security**: Multiple layers of protection including CAPTCHA and SMS verification
4. **Scalability**: Designed for horizontal scaling with caching and database optimization
5. **Monitoring**: Comprehensive metrics and alerting for operational visibility

The system enforces strict voting constraints (one vote per candidate per device, max 3 total votes) while maintaining a simple user experience and preventing casual fraud through multiple security mechanisms.

```


Created a design document for the "America's Got Talent" voting system. The document includes:

## What's included:

### Frontend Design
- UI component specifications (text input, submit button, success/error states)
- User flow diagrams
- API integration specifications

### Backend Design
- System architecture diagram
- API endpoint specifications (POST /api/vote, verification endpoints)
- Data models (votes, device tokens, candidates, rate limiting, SMS verification)
- Core algorithms:
  - Candidate normalization and validation
  - Device fingerprinting
  - Device token management
  - Vote validation logic
  - Rate limiting algorithm
  - Fraud detection heuristics
  - Main vote processing flow

### Security Features
- Device fingerprinting strategy
- Token management approach
- IP address handling
- CAPTCHA integration (Google reCAPTCHA v3 or hCaptcha)
- SMS verification flow (Twilio/AWS SNS)

### Supporting Systems
- Caching strategy (4-layer Redis cache)
- Rate limiting (sliding window)
- Fraud detection (risk scoring with multiple factors)
- Error handling and monitoring
- Scalability considerations

The document is implementation-free and includes:
- Request/response examples
- Architecture flow diagrams
- Database schema specifications
- Algorithm pseudocode
- Configuration considerations

The design enforces the constraints (one vote per candidate per device, max 3 total votes) and includes anti-fraud mechanisms (rate limiting, caching, CAPTCHA/SMS verification) as specified.

