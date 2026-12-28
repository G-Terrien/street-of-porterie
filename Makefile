#---------------------------------------------------------------------------------------------------------------------
# TARGET is the name of the output.
# BUILD is the directory where object files & intermediate files will be placed.
# LIBBUTANO is the main directory of butano library (https://github.com/GValiente/butano).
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
DMGAUDIO    :=
DMGAUDIOBACKEND :=  null
ROMTITLE    :=  PORTERIE
ROMCODE     :=  BSPT
USERFLAGS   :=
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
