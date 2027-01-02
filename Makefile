#---------------------------------------------------------------------------------------------------------------------
# TARGET is the name of the output.
# BUILD is the directory where object files & intermediate files will be placed.
# LIBBUTANO is the main directory of butano library (https://github.com/GValiente/butano).
# AUDIOBACKEND specifies the backend used for audio playback. Supported backends: maxmod, aas, null.
# DMGAUDIOBACKEND specifies the backend used for DMG audio playback. Supported backends: default, null.
#---------------------------------------------------------------------------------------------------------------------
TARGET      :=  street_of_porterie
BUILD       :=  build
LIBBUTANO   ?=  $(realpath ../butano/butano)
ifeq ($(strip $(LIBBUTANO)),)
    LIBBUTANO  :=  /workspace/butano/butano
endif
export LIBBUTANOABS := $(LIBBUTANO)
PYTHON      :=  python3
SOURCES     :=  src
INCLUDES    :=  include
DATA        :=
GRAPHICS    :=  graphics
AUDIO       :=  audio
AUDIOBACKEND :=  maxmod
AUDIOTOOL       :=
DMGAUDIO    :=  dmg_audio
DMGAUDIOBACKEND :=  default
ROMTITLE    :=  PORTERIE
ROMCODE     :=  SOPR
USERFLAGS   :=  -DBN_CFG_AUDIO_MAX_SOUND_CHANNELS=16
USERCXXFLAGS    :=
USERASFLAGS :=
USERLDFLAGS :=
USERLIBDIRS :=
USERLIBS    :=
DEFAULTLIBS :=
STACKTRACE  :=
USERBUILD   :=
EXTTOOL     :=

#---------------------------------------------------------------------------------------------------------------------
# Butano library:
#---------------------------------------------------------------------------------------------------------------------
include $(LIBBUTANOABS)/butano.mak
