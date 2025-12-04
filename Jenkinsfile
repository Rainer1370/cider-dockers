pipeline {
    agent
    {
        label 'SGSW02'
    }
    stages {
        stage('Build') {
            steps {
                sshagent(credentials: ["CIDER_SSH_KEY"]) {
                    echo 'Building..'
                    sh '''
                        # Skip git lfs pull here to avoid build failing due to smudge error
                        # Source: https://stackoverflow.com/questions/70538814/jenkins-git-checkout-freezing-on-credentials-for-lfs
                        export GIT_LFS_SKIP_SMUDGE=1

                        ./scripts/initialize_system.sh mx-4127
                        make -j pyuic-all
                    '''
                }
            }
        }
        stage('Test') {
            parallel {
                stage("Linters") {
                    steps {
                        script {
                            def branchName = env.BRANCH_NAME
                            sh "make linters BRANCH=${branchName}"
                        }
                    }
                }
                stage('Unit Tests') {
                    steps {
                        echo 'Running unit tests..'
                        sh """
                            # This makes sure that the the environment points to the
                            # correct location even if another branch changes this environment variable
                            export CIDER_REPO="${WORKSPACE}"
                            echo "New Repo Location is: \${CIDER_REPO}"

                            ./tests/run_unit_tests.sh -i
                        """
                    }
                }
                stage('GUI Tests') {
                    steps {
                        echo 'Running GUI tests..'
                        sh '''
                        # Sources the bashrc file to load environment variables
                        source ~/.bashrc

                        # Install latest version of xvfb with the -y to auto-accept any y/n prompts
                        dnf install -y xorg-x11-server-Xvfb

                        # This is required to run the webengine to be loaded in the GUI.
                        export QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox"

                        # Run the test in a virtual display
                        scripts/xvfb-run-safe.sh --server-args="-screen 0, 1920x1080x24" poetry run pytest tests/mvc/test_main_window.py
                        '''
                    }
                }
            }
        }
        stage('Generate manual shadobox driver updates') {
            steps {
                sh '''
                source ~/.bashrc
                ./scripts/generate_shadobox_driver_update.sh
                '''
            }
        }
        stage('Deploy') {
            when {
                    expression {
                        env.BRANCH_NAME == 'master' || isTaggedBuild()
                    }
            }
            steps {
                script {
                    echo 'Deploying...'
                    // Get the version
                    def isReleaseBuild = isRelease()
                    def currentTag = getLastTag(isReleaseBuild)

                    echo "Current Version: ${currentTag}"
                    sh """
                    source ~/.bashrc
                    pyenv local 3.11
                    poetry env use 3.11

                    ./scripts/create_cider_installer.sh -t ${currentTag}
                    """

                    // If isReleaseBuild then deploy to Releases else to Dev
                    def destinationPath = isReleaseBuild ? '/mnt/build1/Releases/CIDER' : '/mnt/build1/Dev/CIDER'
                    def outputFolder = "dist/installer"
                    def fileName = "cider-${currentTag}"

                    // Using single quotes to prevent Groovy from interpolating the
                    // shell variables, but using withEnv to allow us to access
                    // Groovy's variables
                    withEnv([
                        "fileName=${fileName}",
                        "outputFolder=${outputFolder}",
                        "destinationPath=${destinationPath}"
                    ]) {
                        sh '''
                        # Add the OS to the installer name
                        source /etc/os-release
                        os_tag="${ID}${VERSION_ID%%.*}"
                        arch=$(uname -m)
                        fileNameWithOS="${fileName}-${os_tag}-${arch}"

                        cd ${outputFolder}
                        zip -r --symlinks ${fileNameWithOS}.zip ${fileName}
                        mv ${fileNameWithOS}.zip ${destinationPath}
                        '''
                    }
                }
            }
        }
    }
}

def getLastTag(isReleaseBuild) {
    echo 'Getting recent tag'
    def currentTag = sh(script: 'git describe --tags --abbrev=0', returnStdout: true).trim()

    def strippedTag = stripTagName(currentTag)

    if (isReleaseBuild) {
        return "${strippedTag}.0"
    }
    else {
        return "${strippedTag}.${env.BUILD_NUMBER}"
    }
}

def isTaggedBuild() {
    if (env.TAG_NAME == null) {
        echo "Build was not triggered by a manual tag"
        return false
    }
    else {
        // Check the tag name isn't empty
        return env.TAG_NAME != ""
    }
}

def isRelease() {
    if (isTaggedBuild() && env.TAG_NAME.contains("_release")) {
        echo "This is a release build with tag ${env.TAG_NAME}"
        return true
    }
    else {
        echo "This is a development build"
        return false
    }
}

def stripTagName(tagName) {
    // Replace anything after the first '_' in the tag name
    return tagName.replaceFirst(/_.*/, '')
}