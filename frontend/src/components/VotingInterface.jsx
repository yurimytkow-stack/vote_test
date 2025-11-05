import React, { useState, useEffect, useRef } from 'react'
import { submitVote, generateDeviceFingerprint } from '../services/api'
import './VotingInterface.css'

const VotingInterface = () => {
  const [candidateName, setCandidateName] = useState('')
  const [deviceToken, setDeviceToken] = useState(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState(null)
  const [messageType, setMessageType] = useState(null)
  const inputRef = useRef(null)

  useEffect(() => {
    const savedToken = localStorage.getItem('deviceToken')
    if (savedToken) {
      setDeviceToken(savedToken)
    }

    if (inputRef.current) {
      inputRef.current.focus()
    }
  }, [])

  useEffect(() => {
    if (message) {
      const timer = setTimeout(() => {
        setMessage(null)
        setMessageType(null)
      }, 5000)
      return () => clearTimeout(timer)
    }
  }, [message])

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!candidateName.trim()) {
      showMessage('Please enter a candidate name', 'error')
      return
    }

    if (loading) return

    setLoading(true)
    setMessage(null)
    setMessageType(null)

    try {
      const fingerprint = generateDeviceFingerprint()

      const response = await submitVote({
        candidateLastName: candidateName.trim(),
        deviceToken: deviceToken,
        deviceFingerprint: fingerprint,
        user_agent: navigator.userAgent,
        screen_resolution: `${window.screen.width}x${window.screen.height}`,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        language: navigator.language,
        platform: navigator.platform
      })

      if (response.success) {
        showMessage('Vote successfully recorded!', 'success')
        
        if (response.deviceToken) {
          localStorage.setItem('deviceToken', response.deviceToken)
          setDeviceToken(response.deviceToken)
        }

        setCandidateName('')

        if (inputRef.current) {
          inputRef.current.focus()
        }
      } else {
        showMessage(response.error || 'An error occurred', 'error')
      }
    } catch (error) {
      let errorMessage = 'An error occurred while submitting your vote'
      
      if (error.response) {
        const errorData = error.response.data
        if (typeof errorData === 'object' && errorData.detail) {
          if (typeof errorData.detail === 'object') {
            errorMessage = errorData.detail.error || errorMessage
          } else {
            errorMessage = errorData.detail
          }
        } else if (errorData.error) {
          errorMessage = errorData.error
        }
      } else if (error.message) {
        errorMessage = error.message
      }

      if (error.response?.status === 403) {
        const errorData = error.response.data
        if (errorData?.detail?.requiresVerification) {
          const verificationType = errorData.detail.verificationType
          if (verificationType === 'CAPTCHA') {
            errorMessage = 'CAPTCHA verification required. This feature is not yet implemented in the UI.'
          } else if (verificationType === 'SMS') {
            errorMessage = 'SMS verification required. This feature is not yet implemented in the UI.'
          }
        }
      }

      showMessage(errorMessage, 'error')
    } finally {
      setLoading(false)
    }
  }

  const showMessage = (text, type) => {
    setMessage(text)
    setMessageType(type)
  }

  const dismissMessage = () => {
    setMessage(null)
    setMessageType(null)
  }

  return (
    <div className="voting-interface">
      <div className="voting-header">
        <h1>America's Got Talent - Voting</h1>
      </div>

      <form onSubmit={handleSubmit} className="voting-form">
        {message && (
          <div className={`message ${messageType}`}>
            <span className="message-icon">
              {messageType === 'success' ? '✓' : '✗'}
            </span>
            <span className="message-text">{message}</span>
            <button
              type="button"
              className="message-dismiss"
              onClick={dismissMessage}
              aria-label="Dismiss message"
            >
              ×
            </button>
          </div>
        )}

        <div className="form-group">
          <label htmlFor="candidate-name">Enter Contestant's Last Name:</label>
          <input
            ref={inputRef}
            id="candidate-name"
            type="text"
            value={candidateName}
            onChange={(e) => setCandidateName(e.target.value)}
            placeholder="Enter last name"
            maxLength={50}
            disabled={loading}
            autoFocus
          />
        </div>

        <button
          type="submit"
          className="submit-button"
          disabled={loading || !candidateName.trim()}
        >
          {loading ? (
            <>
              <span className="spinner"></span>
              Submitting...
            </>
          ) : (
            'Submit Vote'
          )}
        </button>
      </form>
    </div>
  )
}

export default VotingInterface

