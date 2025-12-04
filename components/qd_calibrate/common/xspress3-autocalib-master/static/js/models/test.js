define(['backbone', 'pako-inflate', 'untar'], function(Backbone, pako, untar) {

	return Backbone.Model.extend({
		url: '/test',

		defaults: {
			files: [],
			date: null
		},

		initialize: function(atts) {
			this.loaded = $.Deferred()

			if (this.get('file')) {
				this.set({ name: this.get('file').name.replace('.tar.gz', '') })
				this.readFile()
			}
		},

		readFile: function() {
			var reader = new FileReader()

			app.status({ message: 'Reading '+ this.get('name') })
            reader.onload = this.fileRead.bind(this)
            reader.readAsBinaryString(this.get('file'))
		},

		fileRead: function(e) {
			app.status({ message: 'Read '+ this.get('name') })
			var tar = pako.inflate(e.target.result)
			console.log('tar', tar.buffer)
			untar(tar.buffer).then(this.parseFiles.bind(this))
		},

		parseFiles: function(files) {
			var enc = new TextDecoder();
			console.log(files)
			_.each(files, function(f) {
				if (f.name.endsWith('.json')) {
					var base = f.name.replace('.json', '').replace(/[\w-\s]+\//, '')
					var parsed = JSON.parse(enc.decode(f.buffer))
					console.log(f, f.buffer, parsed)
					this.set(base, parsed)
				} else {
					this.set({ date: new Date(f.mtime*1000) })
				}
			}, this)

			console.log('test', this, files)
			this.loaded.resolve()
		},

	})

})