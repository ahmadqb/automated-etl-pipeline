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
        stage('Data quality tests') {
            steps { sh 'pytest -v --junitxml=test-report.xml' }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'test-report.xml'
        }
        failure {
            sh 'curl -s -X POST -H "Content-type: application/json" --data "{\\"text\\":\\":x: Pipeline build #${BUILD_NUMBER} FAILED - ${BUILD_URL}\\"}" "$SLACK_WEBHOOK_URL"'
        }
        success {
            sh 'curl -s -X POST -H "Content-type: application/json" --data "{\\"text\\":\\":white_check_mark: Pipeline build #${BUILD_NUMBER} passed - all data-quality tests green\\"}" "$SLACK_WEBHOOK_URL"'
        }
    }
}