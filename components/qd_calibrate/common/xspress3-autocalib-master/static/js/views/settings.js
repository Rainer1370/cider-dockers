define(['marionette',
    'views/form',
	'tpl!templates/settings.html'
	], function(Marionette, 
        FormView,
        template) {


	return FormView.extend({
		template: template,
        storeOnValidate: true,
        storeNotSilent: true,
        className: 'content',
        
        createModel: function() {

        },

        onRender: function() {
            _.each(this.model.attributes, function(v, k) {
                console.log(k,typeof(this.model.get(k)) == typeof(false))
                if (typeof(this.model.get(k)) == typeof(false)) {
                    if (this.model.get(k)) this.$el.find('input[name='+k+']').prop('checked', true)
                } else this.$el.find('[name='+k+']').val(this.model.get(k))
            }, this)
        }

	})

})