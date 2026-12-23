###############################################
# Frontend Build
###############################################
# KH: base images from mirror.gcr.io, Google's copy of Docker Hub with the same digests (D108): Docker Hub
# refuses GitHub's shared runners at times (429)
FROM mirror.gcr.io/library/node:26@sha256:92161bd46fb90ae229ff170d73c37f231bb152f52d2264b72b8ac5d00c760f21 \
    AS frontend-builder

# renovate: datasource=npm depName=pnpm
RUN npm install --global pnpm@12.27.0

WORKDIR /frontend

COPY frontend .

# The lang files import the seeded ingredient unit names, which live with the backend rather
# than in frontend/. Copy them to the same path they occupy in the repo, so the relative import
# in app/lang/locales/*.ts resolves identically here and in local dev.
COPY mealie/repos/seed/resources/units/locales /mealie/repos/seed/resources/units/locales

RUN pnpm clean-install

RUN pnpm generate

###############################################
# KH: Voice model (P7.5)
# The small German Vosk model (Apache-2.0), pinned by SHA-256 and repacked as the .tar.gz that vosk-browser loads.
# The app serves it itself, so the browser never fetches it from a third party.
###############################################
# KH: mirror.gcr.io (D108)
FROM mirror.gcr.io/library/alpine:3.22@sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f AS voice-model
RUN apk add --no-cache curl unzip
WORKDIR /model
RUN curl -sSfL -o model.zip https://alphacephei.com/vosk/models/vosk-model-small-de-0.15.zip \
    && echo "b7e53c90b1f0a38456f4cd62b366ecd58803cd97cd42b06438e2c131713d5e43  model.zip" | sha256sum -c - \
    && unzip -q model.zip \
    && mkdir /out \
    && tar czf /out/vosk-model-small-de-0.15.tar.gz vosk-model-small-de-0.15

###############################################
# Base Image - Python
###############################################
# KH: mirror.gcr.io (D108)
FROM mirror.gcr.io/library/python:3.14-slim@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0 \
    AS python-base

ENV MEALIE_HOME="/app"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    PIP_DEFAULT_TIMEOUT=100 \
    VENV_PATH="/opt/mealie"

# prepend venv to path
ENV PATH="$VENV_PATH/bin:$PATH"

# create user account
RUN useradd -u 911 -U -d $MEALIE_HOME -s /bin/bash abc \
    && usermod -G users abc \
    && mkdir $MEALIE_HOME

###############################################
# Backend Package Build
###############################################
FROM python-base AS backend-builder
RUN apt-get update \
    && apt-get install --no-install-recommends -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# renovate: datasource=pypi depName=uv
RUN pip install uv==0.13.13

# Install from the committed lockfile; never re-resolve. The rolling
# `exclude-newer` cooling window (pyproject [tool.uv]) would otherwise make
# `uv export` below re-resolve and fail on in-window pins.
ENV UV_FROZEN=1

WORKDIR /mealie

# copy project files here to ensure they will be cached.
COPY uv.lock pyproject.toml ./
COPY mealie ./mealie

# Copy frontend to package it into the wheel
COPY --from=frontend-builder /frontend/dist ./mealie/frontend

# Build the source and binary package
RUN uv build --out-dir dist

# dependencies.txt changes only when uv.lock does, so the venv build can cache
# the install. requirements.txt adds the wheel that was just built, so an
# install from it gets that exact one.
RUN uv export --no-dev --no-editable --no-emit-project --extra pgsql --format requirements-txt --output-file dist/dependencies.txt \
    && cp dist/dependencies.txt dist/requirements.txt \
    && MEALIE_VERSION=$(python -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['project']['version'])") \
    && echo "mealie[pgsql]==${MEALIE_VERSION} \\" >> dist/requirements.txt \
    && pip hash dist/mealie-${MEALIE_VERSION}-py3-none-any.whl | tail -n1 | tr -d '\n' >> dist/requirements.txt \
    && echo " \\" >> dist/requirements.txt \
    && pip hash dist/mealie-${MEALIE_VERSION}.tar.gz | tail -n1 >> dist/requirements.txt

###############################################
# Package Container
# Only role is to hold the packages, or be overridden by a --build-context flag.
###############################################
FROM scratch AS packages
COPY --from=backend-builder /mealie/dist /

###############################################
# Python Virtual Environment Build
###############################################
# Install packages required to build the venv, in parallel to building the wheel
FROM python-base AS venv-builder-base
RUN apt-get update \
    && apt-get install --no-install-recommends -y \
    build-essential \
    libpq-dev \
    libwebp-dev \
    ffmpeg \
    # LDAP Dependencies
    libsasl2-dev libldap2-dev libssl-dev \
    gnupg gnupg2 gnupg1 \
    && rm -rf /var/lib/apt/lists/*
RUN python3 -m venv --upgrade-deps $VENV_PATH

# Install the wheel and all dependencies into the venv
FROM venv-builder-base AS venv-builder

# Cache key is dependencies.txt, so a mealie-only commit reuses this layer.
COPY --from=packages dependencies.txt /dist/dependencies.txt
RUN . $VENV_PATH/bin/activate \
    && pip install --require-hashes -r /dist/dependencies.txt

# Copy built package (wheel) and its dependency requirements
COPY --from=packages * /dist/

# The dependencies are already in place, so pip only installs mealie itself.
RUN . $VENV_PATH/bin/activate \
    && pip install --require-hashes -r /dist/requirements.txt --find-links /dist

###############################################
# Production Image
###############################################
FROM python-base AS production
ENV PRODUCTION=true
ENV TESTING=false

ARG COMMIT
ENV GIT_COMMIT_HASH=$COMMIT

RUN apt-get update \
    && apt-get install --no-install-recommends -y \
    curl \
    ffmpeg \
    gosu \
    iproute2 \
    libldap-common \
    libldap2 \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# KH: text layout for the server-side PDF of a cookbook (D100, WeasyPrint); the book's fonts come with the app
# (mealie/kh/books/fonts, D105), DejaVu only for signs they lack
RUN apt-get update \
    && apt-get install --no-install-recommends -y \
    fonts-dejavu-core \
    libharfbuzz-subset0 \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    && rm -rf /var/lib/apt/lists/*

# KH: the voice model, served by the SPA module next to the app (P7.5); the Workbox precache only takes js, css, html
# and images, so it is fetched on first use only.
COPY --from=voice-model /out/ $VENV_PATH/lib/python3.14/site-packages/mealie/frontend/kh-models/

# create directory used for Docker Secrets
RUN mkdir -p /run/secrets

# Copy venv into image. It contains a fully-installed mealie backend and frontend.
COPY --from=venv-builder $VENV_PATH $VENV_PATH

# KH: fail the build when the frontend is not where the voice model COPY above assumes (python3.14 site-packages, the
# folder the SPA module serves); otherwise a Python bump would ship a model the app never serves.
RUN test -f $VENV_PATH/lib/python3.14/site-packages/mealie/frontend/index.html \
    && test -d $VENV_PATH/lib/python3.14/site-packages/mealie/frontend/kh-models

# install nltk data for the ingredient parser
ENV NLTK_DATA="/nltk_data/"
COPY ./docker/setup_nltk_data.sh $MEALIE_HOME/setup_nltk_data.sh
RUN chmod +x $MEALIE_HOME/setup_nltk_data.sh && $MEALIE_HOME/setup_nltk_data.sh

VOLUME [ "$MEALIE_HOME/data/" ]
ENV APP_PORT=9000

EXPOSE ${APP_PORT}

COPY ./docker/healthcheck.sh $MEALIE_HOME/healthcheck.sh
RUN chmod +x $MEALIE_HOME/healthcheck.sh
HEALTHCHECK CMD $MEALIE_HOME/healthcheck.sh

ENV HOST=0.0.0.0

EXPOSE ${APP_PORT}
COPY ./docker/entry.sh $MEALIE_HOME/run.sh

RUN chmod +x $MEALIE_HOME/run.sh

# KH: ship the ops files with every image, so auto_update.sh can install the matching compose
# file and scripts without git on the server (D29); .dockerignore keeps .env and data out.
COPY kh/ops /app/kh-bundle/kh/ops
# KH: the third-party notices the About page shows (P8.1); one source, the file in docs/kh
COPY docs/kh/THIRD_PARTY_NOTICES.md /app/kh-docs/THIRD_PARTY_NOTICES.md
COPY mealie/core/settings/settings.py /app/kh-bundle/mealie/core/settings/settings.py

ENTRYPOINT ["/app/run.sh"]
