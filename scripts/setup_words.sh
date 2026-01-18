# Create words directory if it doesn't exist
mkdir -p ./words

curl https://raw.githubusercontent.com/david47k/top-english-wordlists/refs/heads/master/top_english_words_lower_10000.txt > ./words/english_top_5000.txt
curl https://raw.githubusercontent.com/Jonny-exe/German-Words-Library/refs/heads/master/German-words-5000-words.json > ./words/german_top_5000.json

# Remove [, ], " and , from the json file
sed -i 's/\[//g; s/\]//g; s/"//g; s/,//g' ./words/german_top_5000.json

# Rename the file to .txt extension
mv ./words/german_top_5000.json ./words/german_top_5000.txt
