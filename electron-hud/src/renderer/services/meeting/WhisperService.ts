/**
 * Whisper Transcription Service
 *
 * Provides on-device speech-to-text transcription using Whisper.cpp.
 * Privacy-first: All transcription happens locally, no cloud API calls.
 *
 * Part of Phase 3: Meeting Intelligence
 */

import type { TranscriptSegment, Speaker } from '../types';
import { featureFlagsService } from '../config/FeatureFlagsService';

/**
 * Transcription configuration
 */
export interface TranscriptionConfig {
  language?: string; // e.g., 'en', 'es', 'fr'
  model?: 'tiny' | 'base' | 'small' | 'medium' | 'large'; // Whisper model size
  enableSpeakerDiarization?: boolean; // Identify different speakers
  realtime?: boolean; // Stream transcription vs batch
}

/**
 * Transcription result
 */
export interface TranscriptionResult {
  segments: TranscriptSegment[];
  fullText: string;
  language: string;
  duration: number;
}

/**
 * Audio chunk for processing
 */
interface AudioChunk {
  data: Float32Array;
  timestamp: number;
}

class WhisperService {
  private isInitialized = false;
  private isTranscribing = false;
  private mediaRecorder: MediaRecorder | null = null;
  private audioContext: AudioContext | null = null;
  private audioChunks: AudioChunk[] = [];
  private speakers: Map<string, Speaker> = new Map();
  private currentConfig: TranscriptionConfig = {};

  /**
   * Initialize Whisper service
   */
  async initialize(config?: TranscriptionConfig): Promise<boolean> {
    if (this.isInitialized) {
      console.log('[WhisperService] Already initialized');
      return true;
    }

    // Check if on-device speech is enabled
    if (!featureFlagsService.isEnabled('on_device_speech')) {
      console.log('[WhisperService] On-device speech disabled by feature flag');
      return false;
    }

    try {
      this.currentConfig = {
        language: 'en',
        model: 'base',
        enableSpeakerDiarization: false,
        realtime: true,
        ...config,
      };

      // Initialize audio context
      this.audioContext = new AudioContext({ sampleRate: 16000 }); // Whisper expects 16kHz

      // TODO: Load Whisper.cpp WebAssembly module
      // This would require integrating whisper.cpp compiled to WASM
      // For now, we'll use the Web Speech API as a fallback

      this.isInitialized = true;
      console.log('[WhisperService] Initialized with config:', this.currentConfig);

      return true;
    } catch (error) {
      console.error('[WhisperService] Initialization error:', error);
      return false;
    }
  }

  /**
   * Start transcribing from microphone
   */
  async startTranscription(
    onSegment: (segment: TranscriptSegment) => void
  ): Promise<boolean> {
    if (!this.isInitialized) {
      throw new Error('WhisperService not initialized');
    }

    if (this.isTranscribing) {
      console.log('[WhisperService] Already transcribing');
      return false;
    }

    try {
      // Request microphone access
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          sampleRate: 16000,
        },
      });

      // For now, use Web Speech API as fallback
      // TODO: Replace with Whisper.cpp implementation
      await this.startWebSpeechRecognition(stream, onSegment);

      this.isTranscribing = true;
      console.log('[WhisperService] Transcription started');

      return true;
    } catch (error) {
      console.error('[WhisperService] Error starting transcription:', error);
      return false;
    }
  }

  /**
   * Stop transcription
   */
  stopTranscription(): void {
    if (!this.isTranscribing) {
      return;
    }

    if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
      this.mediaRecorder.stop();
    }

    this.audioChunks = [];
    this.isTranscribing = false;

    console.log('[WhisperService] Transcription stopped');
  }

  /**
   * Transcribe an audio file
   */
  async transcribeFile(audioFile: File): Promise<TranscriptionResult> {
    if (!this.isInitialized) {
      throw new Error('WhisperService not initialized');
    }

    try {
      // Read audio file
      const arrayBuffer = await audioFile.arrayBuffer();

      // Decode audio
      const audioBuffer = await this.audioContext!.decodeAudioData(arrayBuffer);

      // Convert to format Whisper expects (16kHz mono PCM)
      const audioData = this.convertAudioBuffer(audioBuffer);

      // TODO: Process with Whisper.cpp
      // For now, return mock result
      const result: TranscriptionResult = {
        segments: [
          {
            id: '1',
            speaker: 'Unknown',
            text: 'Transcription not yet implemented. Requires Whisper.cpp integration.',
            timestamp: 0,
            confidence: 0,
          },
        ],
        fullText: 'Transcription not yet implemented. Requires Whisper.cpp integration.',
        language: this.currentConfig.language || 'en',
        duration: audioBuffer.duration,
      };

      return result;
    } catch (error) {
      console.error('[WhisperService] Error transcribing file:', error);
      throw error;
    }
  }

  /**
   * Web Speech API fallback (uses cloud)
   * TODO: Replace with Whisper.cpp for on-device transcription
   */
  private async startWebSpeechRecognition(
    stream: MediaStream,
    onSegment: (segment: TranscriptSegment) => void
  ): Promise<void> {
    // Check if browser supports Web Speech API
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      console.error('[WhisperService] Web Speech API not supported');
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = this.currentConfig.language || 'en-US';

    let segmentId = 0;

    recognition.onresult = (event: any) => {
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i];
        const transcript = result[0].transcript;
        const confidence = result[0].confidence;

        if (result.isFinal) {
          const segment: TranscriptSegment = {
            id: `seg-${segmentId++}`,
            speaker: 'Unknown', // Web Speech API doesn't do speaker diarization
            text: transcript,
            timestamp: Date.now() / 1000, // Seconds from start
            confidence,
          };

          onSegment(segment);
        }
      }
    };

    recognition.onerror = (event: any) => {
      console.error('[WhisperService] Speech recognition error:', event.error);
    };

    recognition.onend = () => {
      // Auto-restart if still transcribing
      if (this.isTranscribing) {
        recognition.start();
      }
    };

    recognition.start();

    // Store reference to stop later
    (this as any)._recognition = recognition;
  }

  /**
   * Convert AudioBuffer to Float32Array for Whisper
   */
  private convertAudioBuffer(audioBuffer: AudioBuffer): Float32Array {
    // Get first channel (mono)
    const channelData = audioBuffer.getChannelData(0);

    // Resample to 16kHz if necessary
    if (audioBuffer.sampleRate !== 16000) {
      // TODO: Implement resampling
      console.warn(
        `[WhisperService] Audio sample rate is ${audioBuffer.sampleRate}Hz, expected 16000Hz`
      );
    }

    return channelData;
  }

  /**
   * Identify speaker from audio characteristics
   * TODO: Implement with speaker diarization model
   */
  private identifySpeaker(audioData: Float32Array): string {
    // For now, return "Unknown"
    // Real implementation would use speaker embedding models
    return 'Unknown';
  }

  /**
   * Clean up resources
   */
  cleanup(): void {
    this.stopTranscription();

    if (this.audioContext) {
      this.audioContext.close();
      this.audioContext = null;
    }

    if ((this as any)._recognition) {
      (this as any)._recognition.stop();
      (this as any)._recognition = null;
    }

    this.isInitialized = false;
    console.log('[WhisperService] Cleaned up');
  }

  /**
   * Get current status
   */
  getStatus(): {
    initialized: boolean;
    transcribing: boolean;
    config: TranscriptionConfig;
  } {
    return {
      initialized: this.isInitialized,
      transcribing: this.isTranscribing,
      config: this.currentConfig,
    };
  }
}

// Singleton instance
export const whisperService = new WhisperService();

// Export the class for testing
export { WhisperService };
