pipeline {
    agent any

    stages {
        stage('Fetch data') {
            steps { sh 'cp -r /project/dataset .' }
        }
        stage('Load raw tables') {
            steps { sh 'python3 load_data.py' }
        }
        stage('Transform to sales') {
            steps { sh 'python3 transform_data.py' }
        }
    }
}