import asyncio
import logging
from enum import Enum, auto
from typing import Callable,Awaitable,Optional,Dict,Tuple


# Set up basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("VoiceFSM")


class VoiceState(Enum):
    IDLE = auto() #waiting for input
    LISTENING = auto() #recording user audio
    THINKING = auto() #processing LLM response
    SPEAKING = auto() #playing TTS audio
    ERROR = auto()  # Handling failures


class VoiceAgentFSM():
    def __init__(self):
        self.state = VoiceState.IDLE


        # Define valid transitions: (Current State, Event) -> Next State
        self._transitions: Dict[Tuple[VoiceState, str], VoiceState] = {
                    (VoiceState.IDLE, "user_spoke"): VoiceState.LISTENING,
                    (VoiceState.LISTENING, "silence_detected"): VoiceState.THINKING,
                    (VoiceState.THINKING, "response_ready"): VoiceState.SPEAKING,
                    (VoiceState.SPEAKING, "audio_finished"): VoiceState.IDLE,
                    (VoiceState.SPEAKING, "user_interrupted"): VoiceState.LISTENING,
                    (VoiceState.THINKING, "error"): VoiceState.ERROR,
                    (VoiceState.ERROR, "reset"): VoiceState.IDLE,
                }
        self._on_enter_callbacks: Dict[VoiceState, Callable[[], Awaitable[None]]] = {}

    def on_enter(self, state: VoiceState, callback: Callable[[], Awaitable[None]]):
                self._on_enter_callbacks[state] = callback


    def trigger(self,event:str):
        key = (self.state,event)

        if key in self._transitions:
            old_state = self.state
            new_state = self._transitions[key]

            #logger event and the two states old and new
            logger.info(f"Event: <yellow>{event}</yellow> | {old_state.name} -> <green>{new_state.name}</green>")
        self.state = new_state
        if new_state in self._on_enter_callbacks:
            await self._on_enter_callbacks[new_state]()

        else:
            logger.warning(f"Invalid Event: <red>{event}</red> ignored in state {self.state.name}")
